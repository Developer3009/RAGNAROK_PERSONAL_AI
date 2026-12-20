"""
ragnarok/agent/self_correction.py
──────────────────────────────────
Self-correction, typed error diagnosis, and upgraded LoopGuard / DoomLoopDetector.

Upgraded with OpenUltron LoopGuard parity while preserving Ragnarok's typed
`ErrorDiagnoser` / `CorrectionAdvice`:
  - Consecutive identical failing calls (classic doom loop)
  - Non-consecutive identical call SHA-256 cap
  - Period-2 / Period-3 ping-pong detection (A-B-A-B, A-B-C-A-B-C)
  - Per-tool poll budget & progress-aware `no_change` detection
  - `warn_before_block` gentle nudge before hard stop
  - Fixed `_is_error()` false positives (e.g. "no errors found", "0 errors")
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

from ragnarok.config import settings

logger = logging.getLogger(__name__)

_BENIGN_ERROR_RE = re.compile(
    r"\b(?:no|zero|0|without)\s+(?:errors?|failures?|exceptions?|issues?)\b",
    re.IGNORECASE,
)


@dataclass
class CorrectionAdvice:
    error_type: str
    message: str
    suggested_alternative: str
    prevent_retry: bool = False

    def format_prompt(self) -> str:
        advice_lines = [
            f"[SELF-CORRECTION ADVICE - {self.error_type}]",
            f"Issue: {self.message}",
            f"Actionable Guidance: {self.suggested_alternative}",
        ]
        if self.prevent_retry:
            advice_lines.append(
                "CRITICAL: Do NOT attempt the exact same tool call with the same arguments. Choose a different tool or modify arguments."
            )
        return "\n".join(advice_lines)


class DoomLoopDetector:
    """
    LoopGuard-upgraded detector catching:
      1. Consecutive identical failures
      2. Non-consecutive identical call repetition (default cap: 3)
      3. Period-2 / Period-3 ping-pong cycles (A-B-A-B, A-B-C-A-B-C)
      4. Repeated no-change outputs (same tool + args + result hash)
      5. Per-tool poll budget (default cap: 6)
    """

    def __init__(
        self,
        max_consecutive_failures: int = 2,
        max_identical_calls: int = 3,
        max_tool_calls: int = 6,
        warn_before_block: bool = False,
    ) -> None:
        self.max_consecutive_failures = max_consecutive_failures
        self.max_identical_calls = max_identical_calls
        self.max_tool_calls = max_tool_calls
        self.warn_before_block = warn_before_block
        self._history: list[dict[str, Any]] = []
        self._warned_sigs: set[str] = set()

    def record_call(self, tool_name: str, args: dict[str, Any], result: str) -> None:
        args_hash = self._hash_args(args)
        result_hash = hashlib.sha256((result or "").encode("utf-8", errors="replace")).hexdigest()[:16]
        is_error = self._is_error(result)
        self._history.append({
            "tool": tool_name,
            "args_hash": args_hash,
            "sig": f"{tool_name}:{args_hash[:16]}",
            "result_hash": result_hash,
            "args": args,
            "is_error": is_error,
            "result_summary": (result or "")[:120],
        })

    def check_loop(self, tool_name: str, args: dict[str, Any]) -> tuple[bool, str]:
        if not self._history:
            return False, ""

        args_hash = self._hash_args(args)
        sig = f"{tool_name}:{args_hash[:16]}"

        # 1. Consecutive identical failures
        consecutive_failures = 0
        for entry in reversed(self._history):
            if entry["tool"] == tool_name and entry["args_hash"] == args_hash and entry["is_error"]:
                consecutive_failures += 1
            else:
                break
        if consecutive_failures >= self.max_consecutive_failures:
            return True, (
                f"DOOM LOOP DETECTED: You have already attempted '{tool_name}' with these exact arguments "
                f"{consecutive_failures} times and received errors. You MUST choose an alternative approach "
                f"or report the blocker to the user."
            )

        # 2. Non-consecutive identical call cap + no-change detection
        same_sig_entries = [e for e in self._history if e["sig"] == sig]
        if len(same_sig_entries) >= self.max_identical_calls:
            if self.warn_before_block and sig not in self._warned_sigs:
                self._warned_sigs.add(sig)
                return False, (
                    f"LOOP WARNING: '{tool_name}' was already called {len(same_sig_entries)} times with identical arguments."
                )
            return True, (
                f"LOOP GUARD BLOCKED: '{tool_name}' with identical arguments already ran {len(same_sig_entries)} times "
                f"this turn. Stop repeating it and synthesize your answer or try a different tool."
            )
        if len(same_sig_entries) >= max(3, self.max_identical_calls) and len({e["result_hash"] for e in same_sig_entries[-2:]}) == 1:
            return True, (
                f"STALL DETECTED: '{tool_name}' returned the exact same output repeatedly with no progress. "
                f"Do not call it again with the same arguments."
            )

        # 3. Period-2 / Period-3 ping-pong cycle check
        recent_sigs = [e["sig"] for e in self._history] + [sig]
        for period in (2, 3):
            if len(recent_sigs) >= period * 2:
                a = recent_sigs[-period:]
                b = recent_sigs[-period * 2:-period]
                if a == b and len(set(a)) > 1:
                    return True, (
                        f"PING-PONG LOOP DETECTED: Period-{period} alternating cycle of tool calls detected. "
                        f"Break the cycle and choose a new strategy or answer the user."
                    )

        # 4. Per-tool poll budget
        counts = Counter(e["tool"] for e in self._history)
        if counts[tool_name] >= self.max_tool_calls:
            return True, (
                f"POLL BUDGET EXCEEDED: Tool '{tool_name}' has already been called {counts[tool_name]} times "
                f"in this turn (limit {self.max_tool_calls}). Summarize findings for the user."
            )

        return False, ""

    def reset(self) -> None:
        self._history.clear()
        self._warned_sigs.clear()

    @staticmethod
    def _hash_args(args: dict[str, Any]) -> str:
        try:
            serialized = json.dumps(args, sort_keys=True, default=str)
        except Exception:
            serialized = str(sorted(args.items()))
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    @staticmethod
    def _is_error(result: str) -> bool:
        text = (result or "").strip()
        if not text:
            return False
        if _BENIGN_ERROR_RE.search(text):
            return text.lower().startswith(("error:", "error ", "failed:", "traceback"))
        lowered = text.lower()
        return (
            lowered.startswith(("error:", "error ", "failed:", "exception:"))
            or "traceback (most recent call last)" in lowered
            or re.search(r"\b(permission denied|not found|timed out|connection refused)\b", lowered) is not None
        )


LoopGuard = DoomLoopDetector


class ErrorDiagnoser:
    """
    Analyzes error messages from tool executions or schema validations
    and produces actionable recovery advice.
    """

    @classmethod
    def diagnose(cls, tool_name: str, args: dict[str, Any], error_str: str) -> CorrectionAdvice:
        err = error_str.lower()

        if "not found" in err or "no such file" in err:
            path = args.get("path") or args.get("filepath") or args.get("filename", "")
            return CorrectionAdvice(
                error_type="FILE_NOT_FOUND",
                message=f"Target path '{path}' does not exist on disk.",
                suggested_alternative=(
                    "Use 'list_dir' to inspect available files in the directory or 'search_files' "
                    "to locate the correct filename before attempting to read or modify it."
                ),
            )

        if "allowlist" in err or "permission" in err or "not allowed" in err or "traversal" in err or "ssrf" in err:
            allowed = ", ".join(str(p) for p in settings.allowed_folders)
            return CorrectionAdvice(
                error_type="PERMISSION_DENIED",
                message="Operation blocked by Ragnarok security policy.",
                suggested_alternative=(
                    f"Ragnarok restricts file operations to allowed folders: [{allowed}] and blocks private/internal URLs. "
                    f"Adjust the target path/URL or ask the user."
                ),
                prevent_retry=True,
            )

        if "missing required" in err or "validation error" in err or "schema" in err:
            return CorrectionAdvice(
                error_type="SCHEMA_VALIDATION_ERROR",
                message=f"Invalid arguments provided for tool '{tool_name}'.",
                suggested_alternative=(
                    f"Review the required schema for '{tool_name}'. Verify argument names, types, "
                    f"and mandatory fields before calling."
                ),
            )

        if "http" in err or "connection" in err or "timeout" in err:
            url = args.get("url", "")
            return CorrectionAdvice(
                error_type="NETWORK_TIMEOUT",
                message=f"Failed to fetch network resource '{url}'.",
                suggested_alternative=(
                    "Verify the URL syntax. If offline or the target server is unreachable, "
                    "rely on existing local knowledge/files or ask the user."
                ),
            )

        return CorrectionAdvice(
            error_type="TOOL_EXECUTION_ERROR",
            message=f"Tool '{tool_name}' failed: {error_str[:120]}",
            suggested_alternative=(
                "Analyze the error message. Consider trying an alternative skill or adjusting "
                "the input arguments to resolve the issue."
            ),
        )
