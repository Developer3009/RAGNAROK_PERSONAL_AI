"""
ragnarok/skills/code_interpreter.py
───────────────────────────────────
Sandboxed Code Interpreter Skill for Ragnarok.

Executes Python or Bash snippets in an isolated per-run workspace using
SubprocessSandbox (sanitized env, timeout enforcement, network disabled) or
an ephemeral Docker container (`--network=none`) when enabled.

Any output files generated during execution (charts .png/.svg, tables .csv,
reports .html/.json) are preserved as artifacts and surfaced to the Web UI.
"""

from __future__ import annotations

import ast
import json
import logging
import os
import shutil
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from ragnarok.config import settings
from ragnarok.safety.sandbox import ResourceGuard, SandboxViolation, SubprocessSandbox
from ragnarok.skills.registry import SkillManifest

logger = logging.getLogger(__name__)

MANIFEST = SkillManifest(
    name="code_interpreter",
    description=(
        "Execute Python or Bash code in a sandboxed workspace for data analysis, math, "
        "plotting, or file processing. Captures stdout, stderr, and generated artifacts."
    ),
    risk_level="high",
    required_permissions=["code_execute"],
    parameters={
        "code": {
            "type": "string",
            "description": "Source code to execute inside the sandboxed workspace.",
        },
        "language": {
            "type": "string",
            "description": "Execution language: 'python' (default) or 'bash'.",
            "enum": ["python", "bash"],
        },
        "timeout_sec": {
            "type": "integer",
            "description": "Maximum execution time in seconds (default from config, max 60).",
        },
    },
    required=["code"],
)

_ARTIFACT_EXTENSIONS = {".png", ".jpg", ".jpeg", ".svg", ".csv", ".json", ".html", ".md", ".txt"}
_ALLOWED_IMPORTS = frozenset({
    "math", "cmath", "statistics", "decimal", "fractions", "random",
    "json", "csv", "re", "string", "textwrap", "datetime", "time", "calendar",
    "collections", "itertools", "functools", "operator", "heapq", "bisect",
    "copy", "dataclasses", "typing", "enum", "hashlib", "hmac", "base64",
    "uuid", "struct", "array", "numbers", "difflib", "pprint", "unicodedata",
})
_BLOCKED_BUILTINS = frozenset({
    "eval", "exec", "compile", "__import__", "input", "breakpoint",
    "getattr", "setattr", "delattr", "globals", "locals", "vars", "dir",
})

# Prepended inside subprocess mode so `open()` stays confined and OS rlimits apply
_SANDBOX_OPEN_PRELUDE = """
import builtins as _rk_builtins
import os as _rk_os
try:
    import resource as _rk_resource
    _rk_resource.setrlimit(_rk_resource.RLIMIT_CPU, (15, 15))
    _rk_resource.setrlimit(_rk_resource.RLIMIT_FSIZE, (16 * 1024 * 1024, 16 * 1024 * 1024))
    _rk_resource.setrlimit(_rk_resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
    del _rk_resource
except Exception:
    pass

def _rk_make_safe_open(_orig_open, _os_mod, _ws):
    def _rk_safe_open(file, *args, **kwargs):
        if isinstance(file, int):
            raise PermissionError("Numeric file descriptor open blocked in sandbox.")
        target = _os_mod.path.realpath(_os_mod.path.join(_ws, str(file)))
        if _os_mod.path.commonpath([_ws, target]) != _ws:
            raise PermissionError(f"Sandbox blocked file access outside workspace: {file}")
        return _orig_open(target, *args, **kwargs)
    return _rk_safe_open

_rk_builtins.open = _rk_make_safe_open(_rk_builtins.open, _rk_os, _rk_os.path.realpath(_rk_os.getcwd()))
del _rk_builtins, _rk_os, _rk_make_safe_open
""".lstrip()


def get_artifacts_root() -> Path:
    root = settings.processed_dir / "artifacts"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _validate_python_ast(code: str) -> str | None:
    """Enforce a strict AST allowlist (imports, dunder attrs, dangerous builtins)."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"SyntaxError at line {exc.lineno}: {exc.msg}"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mod = alias.name.split(".")[0]
                if mod not in _ALLOWED_IMPORTS:
                    return f"Blocked import '{mod}' in sandboxed code interpreter (not in allowlist)."
        elif isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[0]
            if not mod or mod not in _ALLOWED_IMPORTS:
                return f"Blocked import '{mod or 'relative'}' in sandboxed code interpreter (not in allowlist)."
        elif isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            return f"Blocked private/dunder attribute access '{node.attr}' in sandboxed code interpreter."
        elif isinstance(node, ast.Name) and node.id in _BLOCKED_BUILTINS:
            return f"Blocked builtin '{node.id}' in sandboxed code interpreter."
    return None


def execute_code(
    code: str,
    *,
    language: str = "python",
    timeout_sec: float | None = None,
) -> dict[str, Any]:
    """Run code in an isolated workspace and return structured execution telemetry."""
    cfg = settings.code_interpreter_config
    if not cfg.get("enabled", True):
        return {"ok": False, "error": "Code interpreter is disabled in config.toml."}

    timeout = min(float(timeout_sec or cfg.get("timeout_sec", 20)), 60.0)
    max_chars = int(cfg.get("max_output_chars", 12000))
    use_docker = bool(cfg.get("use_docker", False)) and shutil.which("docker") is not None

    lang = (language or "python").lower().strip()
    if lang not in ("python", "bash"):
        return {"ok": False, "error": f"Unsupported language '{lang}'. Use 'python' or 'bash'."}

    if lang == "python":
        ast_err = _validate_python_ast(code)
        if ast_err:
            return {"ok": False, "error": ast_err}
    elif lang == "bash" and not use_docker and os.environ.get("RAGNAROK_ALLOW_UNSANDBOXED_BASH") != "1":
        return {
            "ok": False,
            "error": (
                "Bash execution requires Docker sandboxing (set [code_interpreter].use_docker = true) "
                "or explicit opt-in RAGNAROK_ALLOW_UNSANDBOXED_BASH=1."
            ),
        }

    run_id = uuid.uuid4().hex[:12]
    work_dir = get_artifacts_root() / run_id
    work_dir.mkdir(parents=True, exist_ok=True)

    script_name = "_run.py" if lang == "python" else "_run.sh"
    script_path = work_dir / script_name
    payload = (_SANDBOX_OPEN_PRELUDE + code) if (lang == "python" and not use_docker) else code
    script_path.write_text(payload, encoding="utf-8")

    if use_docker:
        image = str(cfg.get("docker_image", "python:3.12-slim"))
        inner_cmd = ["python", "-I", "-B", f"/workspace/{script_name}"] if lang == "python" else ["bash", f"/workspace/{script_name}"]
        cmd = [
            "docker", "run", "--rm",
            "--network=none",
            "--read-only",
            "--tmpfs", "/tmp:size=64m",
            "--memory=256m",
            "--cpus=1",
            "--pids-limit=100",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--user", "65534:65534",
            "-v", f"{work_dir}:/workspace:rw",
            "-w", "/workspace",
            image,
            *inner_cmd,
        ]
    else:
        base_cmd = [sys.executable, "-I", "-B", "-S", str(script_path)] if lang == "python" else ["bash", str(script_path)]
        # Prefer OS-level network & filesystem isolation on Linux when Docker is unavailable
        if sys.platform.startswith("linux") and shutil.which("bwrap"):
            cmd = [
                "bwrap", "--unshare-net", "--die-with-parent",
                "--ro-bind", "/usr", "/usr",
                "--ro-bind-try", "/lib", "/lib",
                "--ro-bind-try", "/lib64", "/lib64",
                "--bind", str(work_dir), str(work_dir),
                "--tmpfs", "/tmp",
                "--chdir", str(work_dir),
                *base_cmd,
            ]
        elif sys.platform.startswith("linux") and shutil.which("firejail"):
            cmd = ["firejail", "--quiet", "--net=none", "--private=" + str(work_dir), *base_cmd]
        else:
            cmd = base_cmd

    sandbox = SubprocessSandbox(
        path_sandbox=None,
        resource_guard=ResourceGuard(max_read_bytes=max_chars),
        default_timeout_sec=timeout,
    )

    t0 = time.perf_counter()
    try:
        rc, stdout, stderr = sandbox.run_command(cmd, cwd=work_dir, timeout_sec=timeout, allow_network=False)
    except SandboxViolation as exc:
        return {
            "ok": False,
            "run_id": run_id,
            "error": str(exc),
            "stdout": "",
            "stderr": str(exc),
            "artifacts": [],
        }

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    artifacts: list[dict[str, str]] = []
    for f in sorted(work_dir.iterdir()):
        if f.name == script_name or not f.is_file():
            continue
        if f.suffix.lower() in _ARTIFACT_EXTENSIONS:
            artifacts.append({
                "name": f.name,
                "url": f"/api/artifacts/{run_id}/{f.name}",
                "ext": f.suffix.lower().lstrip("."),
            })

    return {
        "ok": rc == 0,
        "run_id": run_id,
        "returncode": rc,
        "elapsed_ms": elapsed_ms,
        "stdout": stdout.strip(),
        "stderr": stderr.strip(),
        "artifacts": artifacts,
    }


def run(args: dict[str, Any]) -> str:
    code = str(args.get("code") or "")
    if not code.strip():
        return "Error: 'code' argument cannot be empty."
    language = str(args.get("language") or "python")
    timeout = args.get("timeout_sec")
    res = execute_code(code, language=language, timeout_sec=float(timeout) if timeout else None)

    if "error" in res and res["error"]:
        return f"Code Interpreter Error: {res['error']}"

    parts = [f"[Code Interpreter ({language}) exit={res['returncode']} in {res['elapsed_ms']}ms]"]
    if res["stdout"]:
        parts.append(f"STDOUT:\n{res['stdout']}")
    if res["stderr"]:
        parts.append(f"STDERR:\n{res['stderr']}")
    if res["artifacts"]:
        art_lines = "\n".join(f"- {a['name']} -> {a['url']}" for a in res["artifacts"])
        parts.append(f"ARTIFACTS:\n{art_lines}")
    return "\n\n".join(parts)
