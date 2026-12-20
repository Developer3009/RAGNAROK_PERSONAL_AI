"""
ragnarok/safety/phone_link.py
─────────────────────────────
Tailscale / remote-access pairing guard for Ragnarok.

Localhost requests (127.0.0.1, localhost, [::1]) without proxy relay headers
pass directly. Relayed requests (e.g. via Tailscale Serve, carrying
X-Forwarded-For or Tailscale-User-Login, or a non-local Host) are rejected
unless they carry the pairing key in `X-Ragnarok-Phone`.
"""

from __future__ import annotations

import secrets
from pathlib import Path
from typing import Mapping

from ragnarok.config import settings

HEADER = "x-ragnarok-phone"
LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "[::1]", "::1"})


def _key_path() -> Path:
    return settings.db_dir / "phone.key"


def host_of(header: str | None) -> str:
    """Extract hostname without port, preserving IPv6 brackets ('[::1]:8000' -> '[::1]')."""
    raw = (header or "").strip().lower()
    if not raw:
        return ""
    if raw.startswith("["):
        end = raw.find("]")
        return raw[: end + 1] if end != -1 else raw
    return raw.split(":", 1)[0]


def paired() -> bool:
    return _key_path().exists()


def pair() -> str:
    kp = _key_path()
    if not kp.exists():
        kp.parent.mkdir(parents=True, exist_ok=True)
        kp.write_text(secrets.token_urlsafe(24), encoding="utf-8")
        try:
            kp.chmod(0o600)
        except OSError:
            pass
    return kp.read_text(encoding="utf-8").strip()


def unpair() -> None:
    _key_path().unlink(missing_ok=True)


def verify(token: str | None) -> bool:
    kp = _key_path()
    if not token or not kp.exists():
        return False
    stored = kp.read_text(encoding="utf-8").strip()
    return bool(stored) and secrets.compare_digest(token.strip(), stored)


def is_local(headers: Mapping[str, str]) -> bool:
    """True only when Host is localhost AND no proxy/Tailscale relay headers are present."""
    lowered = {k.lower(): v for k, v in headers.items()}
    return (
        host_of(lowered.get("host")) in LOCAL_HOSTS
        and not lowered.get("x-forwarded-for")
        and not lowered.get("tailscale-user-login")
    )
