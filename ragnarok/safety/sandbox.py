"""
ragnarok/safety/sandbox.py
───────────────────────────
Hardened path sandbox and resource guard for Ragnarok.

Provides:
  - PathSandbox: resolves and validates paths against an allowlist,
    rejects traversal attempts, symlink escapes, and hidden paths.
  - ResourceGuard: enforces per-operation character/byte size limits.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Sequence

logger = logging.getLogger(__name__)

# Max bytes allowed for a single file write through a sandboxed path
_DEFAULT_MAX_WRITE_BYTES = 512 * 1024   # 512 KB
# Max bytes for a single file read result
_DEFAULT_MAX_READ_BYTES = 64 * 1024     # 64 KB
# Max number of directory entries returned per list
_DEFAULT_MAX_LIST_ENTRIES = 200


class SandboxViolation(Exception):
    """Raised when a path or resource check fails."""


class PathSandbox:
    """
    Resolves and validates filesystem paths against a configured allowlist.

    All path checks are done after resolving to absolute realpath to prevent
    symlink escape, `..` traversal, and drive-relative tricks on Windows.

    Args:
        allowed_dirs: Iterable of allowed root directories (Path objects or strings).
    """

    def __init__(self, allowed_dirs: Sequence[Path | str]) -> None:
        self._allowed: list[Path] = [Path(d).resolve() for d in allowed_dirs]
        if not self._allowed:
            raise ValueError("PathSandbox requires at least one allowed directory.")

    # ── Public API ─────────────────────────────────────────────────────────────

    def validate(self, raw_path: str | Path, *, must_exist: bool = False) -> Path:
        """
        Resolve and validate `raw_path` against the allowlist.

        Args:
            raw_path:   The path to validate (relative paths resolved from CWD).
            must_exist: If True, raise SandboxViolation if the path doesn't exist.

        Returns:
            The resolved, safe Path.

        Raises:
            SandboxViolation: If the path is outside the allowlist or violates other rules.
        """
        candidate = Path(raw_path)

        # Walk intermediate symlink hops BEFORE resolve() so sensitive names aren't discarded
        self._check_symlink_chain(candidate)

        try:
            resolved = candidate.resolve()
        except (ValueError, OSError) as exc:
            raise SandboxViolation(f"Cannot resolve path '{raw_path}': {exc}") from exc

        # Windows Alternate Data Stream (ADS) and reserved device name defense
        clean_name = resolved.name.rstrip(". ")
        if ":" in resolved.name or ":" in candidate.name.replace(":\\", "").replace(":/", ""):
            # Allow Windows drive prefix like C:\ on candidate while still blocking NTFS ADS
            if ":" in resolved.name:
                raise SandboxViolation(
                    f"Invalid characters or NTFS Alternate Data Stream detected in '{resolved.name}'."
                )
        _RESERVED_DEVICE_NAMES = {
            "CON", "PRN", "AUX", "NUL",
            *(f"COM{i}" for i in range(1, 10)),
            *(f"LPT{i}" for i in range(1, 10)),
        }
        if (
            resolved.stem.rstrip(". ").upper() in _RESERVED_DEVICE_NAMES
            or clean_name.upper() in _RESERVED_DEVICE_NAMES
        ):
            raise SandboxViolation(
                f"Access to reserved Windows system device name '{resolved.name}' is strictly blocked."
            )

        # Protected / sensitive file check (OpenUltron 30+ pattern parity)
        if is_sensitive_file(candidate) or is_sensitive_file(resolved):
            raise SandboxViolation(
                f"Access to protected/sensitive file '{resolved.name}' is strictly forbidden for agent tools."
            )

        # Allowlist check
        matched_root = self._matched_allowlist_root(resolved)
        if matched_root is None:
            allowed_str = ", ".join(str(a) for a in self._allowed)
            raise SandboxViolation(
                f"Path '{resolved}' is outside allowed directories (not within any allowed directory): [{allowed_str}]"
            )

        # Hidden file/dir check relative to the matched allowed root (so roots under ~/.local still work)
        rel_parts = resolved.relative_to(matched_root).parts
        if any(part.startswith(".") and part not in (".", "..") for part in rel_parts):
            raise SandboxViolation(
                f"Access to hidden path '{resolved}' is not permitted."
            )

        if must_exist and not resolved.exists():
            raise SandboxViolation(f"Path does not exist: '{resolved}'")

        return resolved

    def _check_symlink_chain(self, path: Path, max_hops: int = 40) -> None:
        """Inspect up to `max_hops` symlink targets before full resolution."""
        cur = path
        seen: set[str] = set()
        for _ in range(max_hops):
            if is_sensitive_file(cur):
                raise SandboxViolation(
                    f"Access to protected/sensitive path '{cur.name}' is strictly forbidden for agent tools."
                )
            try:
                if not cur.is_symlink():
                    break
                key = str(cur)
                if key in seen:
                    raise SandboxViolation(f"Symlink loop detected at '{cur}'.")
                seen.add(key)
                target = Path(os.readlink(cur))
                cur = target if target.is_absolute() else (cur.parent / target)
                resolved_hop = cur.resolve()
                if not self._in_allowlist(resolved_hop):
                    raise SandboxViolation(
                        f"Symlink '{path}' points outside allowed directories."
                    )
            except SandboxViolation:
                raise
            except OSError:
                break

    def is_allowed(self, raw_path: str | Path) -> bool:
        """Return True if the path passes sandbox validation, False otherwise."""
        try:
            self.validate(raw_path)
            return True
        except SandboxViolation:
            return False

    @property
    def allowed_dirs(self) -> list[Path]:
        return list(self._allowed)

    def allowed_str(self) -> str:
        return ", ".join(str(a) for a in self._allowed)

    # ── Internal ───────────────────────────────────────────────────────────────

    def _matched_allowlist_root(self, resolved: Path) -> Path | None:
        """Return the matching allowed root using relative_to (blocks prefix collisions)."""
        for allowed in self._allowed:
            try:
                resolved.relative_to(allowed)
                return allowed
            except ValueError:
                continue
        return None

    def _in_allowlist(self, resolved: Path) -> bool:
        """Check genuine path containment using relative_to, avoiding prefix collision attacks."""
        return self._matched_allowlist_root(resolved) is not None


_SENSITIVE_NAMES = frozenset({
    "config.toml",
    "settings.toml",
    ".ragnarok_key",
    "security_audit.jsonl",
    "security_audit_merkle.jsonl",
    "ui_token.txt",
    "phone.key",
    "owner.key",
    ".bound_key",
    "secrets.enc",
    "cloud-keys.env",
    ".env",
    ".env.local",
    ".env.production",
    ".env.development",
    ".netrc",
    ".npmrc",
    ".pypirc",
    ".pgpass",
    ".htpasswd",
    ".git-credentials",
    "credentials",
    "credentials.json",
    "shadow",
    "gshadow",
    "passwd",
    "id_rsa",
    "id_rsa.pub",
    "id_ed25519",
    "id_dsa",
    "id_ecdsa",
    "known_hosts",
    "authorized_keys",
})

_SENSITIVE_SUFFIXES = frozenset({
    ".enc", ".key", ".pem", ".p12", ".pfx", ".jks", ".kdbx", ".ovpn", ".ppk",
})


def is_sensitive_file(path: str | Path) -> bool:
    """Return True if `path` matches sensitive credential, key, or config patterns."""
    name = Path(path).name.rstrip(". ").lower()
    if not name:
        return False
    # Handle NTFS ADS stripping ("secret.env::$DATA" -> "secret.env")
    if ":" in name:
        name = name.split(":", 1)[0].rstrip(". ")
    if name in _SENSITIVE_NAMES:
        return True
    if name.startswith(".env.") or name.startswith("password") or name.startswith("id_rsa") or name.startswith("id_ed25519") or name.startswith("id_ecdsa") or name.startswith("id_dsa"):
        return True
    suffix = Path(name).suffix.lower()
    if suffix in _SENSITIVE_SUFFIXES:
        return True
    return False


class ResourceGuard:
    """
    Enforces size limits on tool I/O to prevent runaway reads/writes.

    Args:
        max_write_bytes: Maximum bytes allowed for a single file write.
        max_read_bytes:  Maximum bytes allowed in a single file read result.
        max_list_entries: Maximum directory entries per listing.
    """

    def __init__(
        self,
        max_write_bytes: int = _DEFAULT_MAX_WRITE_BYTES,
        max_read_bytes: int = _DEFAULT_MAX_READ_BYTES,
        max_list_entries: int = _DEFAULT_MAX_LIST_ENTRIES,
    ) -> None:
        self.max_write_bytes = max_write_bytes
        self.max_read_bytes = max_read_bytes
        self.max_list_entries = max_list_entries

    def check_write(self, content: str | bytes) -> None:
        """Raise SandboxViolation if content is too large to write."""
        size = len(content.encode("utf-8") if isinstance(content, str) else content)
        if size > self.max_write_bytes:
            raise SandboxViolation(
                f"Write payload {size:,} bytes exceeds limit of {self.max_write_bytes:,} bytes."
            )

    def truncate_read(self, content: str) -> str:
        """Truncate read content to max_read_bytes, appending a notice if trimmed."""
        encoded = content.encode("utf-8")
        if len(encoded) <= self.max_read_bytes:
            return content
        truncated = encoded[: self.max_read_bytes].decode("utf-8", errors="replace")
        return truncated + f"\n\n[...truncated: output exceeded {self.max_read_bytes:,} bytes]"

    def truncate_listing(self, entries: list[str]) -> list[str]:
        """Cap directory listing at max_list_entries."""
        if len(entries) <= self.max_list_entries:
            return entries
        capped = entries[: self.max_list_entries]
        capped.append(
            f"[...{len(entries) - self.max_list_entries} more entries not shown]"
        )
        return capped


class SubprocessSandbox:
    """
    Executes commands in an isolated, restricted subprocess environment.

    Safety controls:
      - Execution timeout to prevent infinite loops / runaway processes.
      - Enforces working directory within PathSandbox allowed folders.
      - Environment variable sanitization (strips credentials, API keys, tokens).
      - Network isolation: sets offline/isolation flags and can reject network calls.
      - Limits stdout/stderr output size via ResourceGuard.
    """

    def __init__(
        self,
        path_sandbox: PathSandbox | None = None,
        resource_guard: ResourceGuard | None = None,
        default_timeout_sec: float = 5.0,
    ) -> None:
        self.sandbox = path_sandbox
        self.guard = resource_guard or ResourceGuard()
        self.default_timeout_sec = default_timeout_sec

    def _sanitize_env(self) -> dict[str, str]:
        """Produce an isolated minimal environment devoid of secrets."""
        safe_keys = {
            "SYSTEMROOT",
            "PATH",
            "TEMP",
            "TMP",
            "WINDIR",
            "COMSPEC",
            "PYTHONPATH",
            "PYTHONIOENCODING",
        }
        clean_env: dict[str, str] = {}
        for k, v in os.environ.items():
            if k.upper() in safe_keys:
                clean_env[k] = v
        # Ensure offline marker
        clean_env["RAGNAROK_SANDBOX"] = "1"
        clean_env["NO_PROXY"] = "*"
        return clean_env

    def run_command(
        self,
        command: Sequence[str],
        cwd: str | Path | None = None,
        timeout_sec: float | None = None,
        allow_network: bool = False,
    ) -> tuple[int, str, str]:
        """
        Execute command with strict safety limits.

        Returns:
            tuple of (returncode, stdout, stderr)

        Raises:
            SandboxViolation: on path escape, timeout, or disallowed network attempt.
        """
        import subprocess

        timeout = timeout_sec if timeout_sec is not None else self.default_timeout_sec

        # Validate working directory
        working_dir: Path | None = None
        if cwd:
            if self.sandbox:
                working_dir = self.sandbox.validate(cwd, must_exist=True)
            else:
                working_dir = Path(cwd).resolve()

        # Check for disallowed commands (word-boundary match so hex IDs like '53dd' aren't false-positives)
        import re
        import signal
        disallowed_patterns = (
            r"\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r",
            r"\brmdir\s+/s\b",
            r"\bdel\s+/f\b",
            r"\bformat\b",
            r"\bmkfs\b",
            r"\bdd\b",
            r"\bshutdown\b",
            r"\breboot\b",
        )
        cmd_str = " ".join(command).lower()
        if any(re.search(pat, cmd_str) for pat in disallowed_patterns):
            raise SandboxViolation(f"Command '{cmd_str}' contains dangerous operation.")

        if not allow_network:
            # Exact basename check avoids false positives like 'sync'/'launch'/'truncate'
            net_tools = {"curl", "wget", "nc", "ncat", "netcat", "telnet", "ssh", "scp", "sftp", "ftp"}
            exe_base = Path(command[0]).name.lower()
            if exe_base.endswith(".exe"):
                exe_base = exe_base[:-4]
            if exe_base in net_tools:
                raise SandboxViolation(
                    f"Network access disabled in sandbox: cannot execute '{command[0]}'."
                )

        env = self._sanitize_env()
        is_windows = os.name == "nt"

        try:
            proc = subprocess.Popen(
                list(command),
                cwd=str(working_dir) if working_dir else None,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                start_new_session=not is_windows,
            )
            try:
                raw_out, raw_err = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired as exc:
                # Kill the entire process tree so orphan grandchildren cannot survive
                try:
                    if is_windows:
                        subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                            capture_output=True,
                            timeout=5,
                        )
                    else:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except OSError:
                    proc.kill()
                try:
                    proc.communicate(timeout=2)
                except Exception:
                    pass
                raise SandboxViolation(
                    f"Subprocess exceeded safety time limit of {timeout}s: infinite loop or stall aborted."
                ) from exc

            stdout = self.guard.truncate_read(raw_out or "")
            stderr = self.guard.truncate_read(raw_err or "")
            return proc.returncode, stdout, stderr
        except SandboxViolation:
            raise
        except Exception as exc:
            raise SandboxViolation(f"Subprocess execution failed: {exc}") from exc

