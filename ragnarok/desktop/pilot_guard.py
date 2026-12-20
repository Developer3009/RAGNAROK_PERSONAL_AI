"""
ragnarok/desktop/pilot_guard.py
───────────────────────────────
Cross-platform Pilot safety & abort guard (OpenUltron pilot_mode/desktop_control parity).

Provides:
  - Single-run lock preventing overlapping autonomous GUI sessions
  - Double-Esc abort detection (within 1.0s, ignoring self-sent Esc via `quiet_until`)
  - Mouse-move abort detection (`MOVED_PX = 40` from last AI-placed position)
  - 5-minute idle auto-off (`IDLE_TIMEOUT_SEC = 300.0`)
  - Optional background `pynput` Escape listener when installed
"""

from __future__ import annotations

import logging
import math
import threading
import time
from typing import Any

logger = logging.getLogger(__name__)

ESC_DOUBLE_WINDOW_SEC = 1.0
MOVED_PX_ABORT = 40.0
IDLE_TIMEOUT_SEC = 300.0


class PilotAbortGuard:
    """Thread-safe safety controller for autonomous desktop GUI actions."""

    def __init__(
        self,
        *,
        idle_timeout_sec: float = IDLE_TIMEOUT_SEC,
        moved_px: float = MOVED_PX_ABORT,
        esc_window_sec: float = ESC_DOUBLE_WINDOW_SEC,
    ) -> None:
        self.idle_timeout_sec = idle_timeout_sec
        self.moved_px = moved_px
        self.esc_window_sec = esc_window_sec
        self._lock = threading.Lock()
        self._run_lock = threading.Lock()
        self._aborted = False
        self._abort_reason = ""
        self._last_esc_ts = 0.0
        self._quiet_until = 0.0
        self._last_activity_ts = time.monotonic()
        self._last_ai_pos: tuple[int, int] | None = None
        self._listener: Any = None

    def begin_session(self) -> bool:
        """Acquire single-run lock and reset abort state. Returns False if already running."""
        if not self._run_lock.acquire(blocking=False):
            return False
        with self._lock:
            self._aborted = False
            self._abort_reason = ""
            self._last_esc_ts = 0.0
            self._last_activity_ts = time.monotonic()
            self._last_ai_pos = None
        self._start_esc_listener()
        return True

    def end_session(self) -> None:
        self._stop_esc_listener()
        if self._run_lock.locked():
            try:
                self._run_lock.release()
            except RuntimeError:
                pass

    def mark_self_escape(self, grace_sec: float = 0.35) -> None:
        """Ignore Esc key events synthesized by Ragnarok itself for `grace_sec`."""
        with self._lock:
            self._quiet_until = time.monotonic() + grace_sec

    def record_esc_press(self, now: float | None = None) -> bool:
        """Record an Escape press; returns True and aborts if double-pressed within window."""
        ts = time.monotonic() if now is None else now
        with self._lock:
            if ts < self._quiet_until:
                return False
            if self._last_esc_ts > 0 and (ts - self._last_esc_ts) <= self.esc_window_sec:
                self._aborted = True
                self._abort_reason = "Aborted by user double-Esc."
                logger.warning("PilotAbortGuard: %s", self._abort_reason)
                return True
            self._last_esc_ts = ts
            return False

    def record_ai_cursor(self, x: int, y: int) -> None:
        with self._lock:
            self._last_ai_pos = (int(x), int(y))
            self._last_activity_ts = time.monotonic()

    def check_mouse_moved(self, current_x: int, current_y: int) -> bool:
        """Return True and abort if the user physically moved the mouse >= moved_px."""
        with self._lock:
            if self._last_ai_pos is None:
                return False
            ax, ay = self._last_ai_pos
            dist = math.hypot(current_x - ax, current_y - ay)
            if dist >= self.moved_px:
                self._aborted = True
                self._abort_reason = f"Aborted: user moved mouse ({int(dist)}px >= {int(self.moved_px)}px)."
                logger.warning("PilotAbortGuard: %s", self._abort_reason)
                return True
            return False

    def check_idle(self, now: float | None = None) -> bool:
        ts = time.monotonic() if now is None else now
        with self._lock:
            if (ts - self._last_activity_ts) > self.idle_timeout_sec:
                self._aborted = True
                self._abort_reason = f"Aborted: Pilot idle timeout ({int(self.idle_timeout_sec)}s)."
                return True
            return False

    def abort(self, reason: str = "Aborted by user.") -> None:
        with self._lock:
            self._aborted = True
            self._abort_reason = reason

    @property
    def is_aborted(self) -> bool:
        with self._lock:
            return self._aborted

    @property
    def abort_reason(self) -> str:
        with self._lock:
            return self._abort_reason

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "running": self._run_lock.locked(),
                "aborted": self._aborted,
                "reason": self._abort_reason,
                "idle_timeout_sec": self.idle_timeout_sec,
                "moved_px_abort": self.moved_px,
            }

    def _start_esc_listener(self) -> None:
        if self._listener is not None:
            return
        try:
            from pynput import keyboard

            def _on_press(key: Any) -> None:
                if key == keyboard.Key.esc:
                    self.record_esc_press()

            self._listener = keyboard.Listener(on_press=_on_press)
            self._listener.daemon = True
            self._listener.start()
        except Exception:
            self._listener = None

    def _stop_esc_listener(self) -> None:
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None


_pilot_guard: PilotAbortGuard | None = None


def get_pilot_guard() -> PilotAbortGuard:
    global _pilot_guard
    if _pilot_guard is None:
        _pilot_guard = PilotAbortGuard()
    return _pilot_guard
