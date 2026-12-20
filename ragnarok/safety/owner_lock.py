"""
ragnarok/safety/owner_lock.py
─────────────────────────────
Owner lock: optional local secret key that gates high-privilege meta-actions
(such as self-modification, skill forging, or server restart) via ContextVar.
"""

from __future__ import annotations

import secrets
from contextvars import ContextVar
from pathlib import Path

from ragnarok.config import settings

HEADER = "x-ragnarok-owner"
OWNER_ONLY = frozenset({"self_dev", "restart", "forge_skill", "delete_all_memories"})
owner_ok: ContextVar[bool] = ContextVar("ragnarok_owner_ok", default=False)


def _key_path() -> Path:
    return settings.db_dir / "owner.key"


def locked() -> bool:
    return _key_path().exists()


def enable() -> str:
    kp = _key_path()
    if not kp.exists():
        kp.parent.mkdir(parents=True, exist_ok=True)
        kp.write_text(secrets.token_hex(32), encoding="utf-8")
        try:
            kp.chmod(0o600)
        except OSError:
            pass
    return kp.read_text(encoding="utf-8").strip()


def disable() -> None:
    _key_path().unlink(missing_ok=True)


def verify(token: str | None) -> bool:
    kp = _key_path()
    if not token or not kp.exists():
        return False
    stored = kp.read_text(encoding="utf-8").strip()
    return bool(stored) and secrets.compare_digest(token.strip(), stored)


def allowed(action_name: str) -> bool:
    return action_name not in OWNER_ONLY or not locked() or owner_ok.get()
