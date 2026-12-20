"""
ragnarok/safety/taint.py
────────────────────────
Session-level Information Flow Control (IFC) / Taint Tracking for Ragnarok.

Tracks sensitivity labels accumulated from tool outputs during an agent turn:
  - EXTERNAL:     content fetched from the web, email, or external webhooks
  - USER_PRIVATE: local personal files, agenda, emails, or memory records
  - PII:          text containing detected email/phone/SSN/card data
  - SECRET:       text matching secret/token/private-key patterns

SINK_POLICY prevents tainted sessions from exfiltrating SECRET/PII data to
external sinks (e.g. fetch_web, web_agent, channels, or unguarded writes).
"""

from __future__ import annotations

import re
from enum import Enum
from typing import FrozenSet

from ragnarok.safety.secret_masker import SecretMasker


class TaintLabel(str, Enum):
    EXTERNAL = "external"
    USER_PRIVATE = "user_private"
    PII = "pii"
    SECRET = "secret"


# Tool sink -> labels forbidden from flowing into that tool's arguments
SINK_POLICY: dict[str, FrozenSet[TaintLabel]] = {
    "fetch_web": frozenset({TaintLabel.SECRET, TaintLabel.PII}),
    "web_agent": frozenset({TaintLabel.SECRET}),
    "open_browser": frozenset({TaintLabel.SECRET}),
    "email_client": frozenset({TaintLabel.SECRET}),
    "code_interpreter": frozenset({TaintLabel.SECRET}),
}

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+\d{1,3}[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}(?!\d)")
_SSN_RE = re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")

_SOURCE_LABELS: dict[str, FrozenSet[TaintLabel]] = {
    "fetch_web": frozenset({TaintLabel.EXTERNAL}),
    "tavily_news": frozenset({TaintLabel.EXTERNAL}),
    "web_agent": frozenset({TaintLabel.EXTERNAL}),
    "email_client": frozenset({TaintLabel.EXTERNAL, TaintLabel.USER_PRIVATE}),
    "read_file": frozenset({TaintLabel.USER_PRIVATE}),
    "rag_search": frozenset({TaintLabel.USER_PRIVATE}),
    "agenda_manager": frozenset({TaintLabel.USER_PRIVATE}),
    "capture_screen": frozenset({TaintLabel.USER_PRIVATE}),
}


def auto_detect_taint(text: str, source_tool: str = "") -> frozenset[TaintLabel]:
    """Infer taint labels from a tool's name and output text."""
    labels: set[TaintLabel] = set(_SOURCE_LABELS.get(source_tool, frozenset()))
    if not text:
        return frozenset(labels)
    if SecretMasker.looks_secret(text):
        labels.add(TaintLabel.SECRET)
    if _EMAIL_RE.search(text) or _SSN_RE.search(text) or _PHONE_RE.search(text):
        # Ignore common benign example domains
        emails = _EMAIL_RE.findall(text)
        if any(not e.lower().endswith(("@example.com", "@example.org")) for e in emails) or _SSN_RE.search(text) or _PHONE_RE.search(text):
            labels.add(TaintLabel.PII)
    return frozenset(labels)


class TaintSet:
    """Immutable-style tracker accumulating taint labels for an agent session/turn."""

    def __init__(self, initial: FrozenSet[TaintLabel] | None = None) -> None:
        self._labels: frozenset[TaintLabel] = frozenset(initial or ())

    @property
    def labels(self) -> frozenset[TaintLabel]:
        return self._labels

    def add(self, new_labels: FrozenSet[TaintLabel] | set[TaintLabel]) -> None:
        if new_labels:
            self._labels = self._labels | frozenset(new_labels)

    def record_output(self, tool_name: str, text: str) -> frozenset[TaintLabel]:
        detected = auto_detect_taint(text, source_tool=tool_name)
        self.add(detected)
        return detected

    def check_sink(self, tool_name: str, args_text: str = "") -> tuple[bool, str]:
        """
        Verify whether invoking `tool_name` is permitted under SINK_POLICY.

        Only blocks when EITHER the outbound arguments themselves contain secret/PII
        patterns OR a high-risk secret was previously observed and the sink forbids it
        with sensitive outbound data. Returns (allowed, reason).
        """
        forbidden = SINK_POLICY.get(tool_name)
        if not forbidden:
            return True, ""

        arg_labels = auto_detect_taint(args_text)
        direct_hit = forbidden & arg_labels
        if direct_hit:
            names = ", ".join(sorted(l.value for l in direct_hit))
            return False, f"Taint policy blocked '{tool_name}': arguments contain {names} data."

        # If session already holds SECRET and an EXTERNAL untrusted prompt was seen,
        # require caution / block network fetch sinks with encoded/opaque URLs.
        if (
            TaintLabel.SECRET in self._labels
            and TaintLabel.EXTERNAL in self._labels
            and tool_name in ("fetch_web", "email_client")
        ):
            return (
                False,
                f"Taint policy blocked '{tool_name}': session mixes SECRET and EXTERNAL untrusted data.",
            )

        return True, ""
