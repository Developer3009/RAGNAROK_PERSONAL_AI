"""
ragnarok/voice/echo.py
──────────────────────
Ordered n-gram acoustic echo filter (OpenUltron parity).

Prevents a voice assistant from transcribing its own TTS output as a user
prompt or false barge-in by checking for runs of 3+ consecutive matching words
(with 4-char prefix fuzziness for STT variations) over a 20-second rolling
history plus a 0.6s post-speech room-echo tail.
"""

from __future__ import annotations

import re
import threading
import time
from collections import deque

_WORD_RE = re.compile(r"[a-z0-9]+")


def _norm_words(text: str) -> list[str]:
    return _WORD_RE.findall((text or "").lower())


def _word_match(a: str, b: str) -> bool:
    if a == b:
        return True
    return len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4]


def match_ratio(heard: str, spoken: str, min_run: int = 3) -> float:
    """Fraction of `heard` words participating in ordered runs of >= `min_run` matching words."""
    hw = _norm_words(heard)
    sw = _norm_words(spoken)
    if not hw or not sw:
        return 0.0
    matched = [False] * len(hw)
    i = 0
    while i <= len(hw) - min_run:
        best = 0
        for j in range(len(sw)):
            k = 0
            while i + k < len(hw) and j + k < len(sw) and _word_match(hw[i + k], sw[j + k]):
                k += 1
            if k > best:
                best = k
        if best >= min_run:
            for k in range(best):
                matched[i + k] = True
            i += best
        else:
            i += 1
    return sum(matched) / len(hw)


def is_own_echo(heard: str, spoken_recent: str, *, min_words: int = 4, min_ratio: float = 0.70) -> bool:
    """True when `heard` appears to be an echo of `spoken_recent`."""
    hw = _norm_words(heard)
    if len(hw) < min_words:
        return False
    return match_ratio(heard, spoken_recent, min_run=3) >= min_ratio


def is_valid_barge_in(heard: str, spoken_recent: str) -> bool:
    """True when a user utterance during TTS is distinct enough (3+ words, <30% echo) to interrupt."""
    hw = _norm_words(heard)
    if len(hw) < 3:
        return False
    return match_ratio(heard, spoken_recent, min_run=3) < 0.30


class EchoFilter:
    """Thread-safe 20-second rolling spoken-text history with 0.6s post-TTS tail."""

    def __init__(self, history_sec: float = 20.0, tail_sec: float = 0.6) -> None:
        self._history_sec = history_sec
        self._tail_sec = tail_sec
        self._entries: deque[tuple[float, str]] = deque()
        self._last_ended: float = 0.0
        self._lock = threading.Lock()

    def record_spoken(self, text: str) -> None:
        if not text:
            return
        now = time.monotonic()
        with self._lock:
            self._entries.append((now, text))
            self._last_ended = now
            self._prune(now)

    def _prune(self, now: float) -> None:
        cutoff = now - self._history_sec
        while self._entries and self._entries[0][0] < cutoff:
            self._entries.popleft()

    def recent_text(self) -> str:
        now = time.monotonic()
        with self._lock:
            self._prune(now)
            return " ".join(t for _, t in self._entries)

    def is_echo(self, heard: str) -> bool:
        return is_own_echo(heard, self.recent_text())

    def in_tail(self) -> bool:
        with self._lock:
            return (time.monotonic() - self._last_ended) < self._tail_sec
