"""
ragnarok/prompt/time_context.py
───────────────────────────────
Per-request IANA timezone grounding via contextvars (OpenUltron parity).
Prevents concurrent requests from leaking timezone settings across sessions.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Iterator
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_REQUEST_TZ: ContextVar[str | None] = ContextVar("ragnarok_request_tz", default=None)


def get_current_tz_name() -> str:
    tz_name = _REQUEST_TZ.get()
    if tz_name:
        return tz_name
    local_tz = datetime.now().astimezone().tzinfo
    return str(local_tz) if local_tz else "UTC"


@contextmanager
def set_request_timezone(tz_name: str | None) -> Iterator[None]:
    token = _REQUEST_TZ.set(tz_name.strip() if tz_name else None)
    try:
        yield
    finally:
        _REQUEST_TZ.reset(token)


def format_time_context(tz_name: str | None = None) -> str:
    """Return a concise timestamp grounding block in the user's timezone."""
    chosen = (tz_name or _REQUEST_TZ.get() or "").strip()
    now_utc = datetime.now(timezone.utc)
    tz_label = "local"
    now_local = now_utc.astimezone()

    if chosen:
        try:
            zi = ZoneInfo(chosen)
            now_local = now_utc.astimezone(zi)
            tz_label = chosen
        except (ZoneInfoNotFoundError, ValueError):
            tz_label = str(now_local.tzinfo or "UTC")
    else:
        tz_label = str(now_local.tzinfo or "UTC")

    offset = now_local.strftime("%z")
    offset_fmt = f"{offset[:3]}:{offset[3:]}" if len(offset) == 5 else offset
    return (
        f"Current local time: {now_local.strftime('%A, %Y-%m-%d %H:%M')} "
        f"({tz_label}, UTC{offset_fmt})."
    )
