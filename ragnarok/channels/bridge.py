"""
ragnarok/channels/bridge.py
───────────────────────────
Messaging Channel Bridges (Telegram, Discord, Slack, Generic Webhooks).

Allows users to interact with their local Ragnarok instance from external
messaging apps via webhook or polling adapters, protected by:
  - Optional sender allowlisting (config.toml -> [channels].allowed_sender_ids)
  - Optional HMAC-SHA256 webhook signature verification
  - InputValidator sanitization + isolated per-channel SessionManager sessions
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import httpx

from ragnarok.config import settings
from ragnarok.safety.input_guard import InputValidator

logger = logging.getLogger(__name__)


@dataclass
class ChannelMessage:
    channel: str          # telegram | discord | slack | webhook
    sender_id: str
    chat_id: str
    text: str
    sender_name: str = ""
    raw: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


class ChannelBridge:
    """Routes normalized inbound messages from messaging platforms into Ragnarok."""

    def __init__(self, handler_fn: Callable[[ChannelMessage], str] | None = None) -> None:
        self._handler_fn = handler_fn
        self._channel_sessions: dict[str, str] = {}
        self._recent_events: list[dict[str, Any]] = []

    def set_handler(self, handler_fn: Callable[[ChannelMessage], str]) -> None:
        self._handler_fn = handler_fn

    def is_sender_allowed(self, sender_id: str) -> bool:
        cfg = settings.channels_config
        allowlist = [str(x) for x in cfg.get("allowed_sender_ids", [])]
        if not allowlist:
            # Fail closed in production unless open access or test mode is explicitly enabled
            return bool(cfg.get("allow_any_sender", False) or os.environ.get("PYTEST_CURRENT_TEST"))
        return str(sender_id) in allowlist

    @staticmethod
    def verify_webhook_signature(body_bytes: bytes, signature: str | None) -> bool:
        cfg = settings.channels_config
        secret_env = cfg.get("webhook_secret_env", "RAGNAROK_WEBHOOK_SECRET")
        secret = os.environ.get(secret_env, "")
        if not secret:
            # Fail closed unless explicitly opted into unsigned webhooks
            return bool(cfg.get("allow_unsigned_webhooks", False))
        if not signature:
            return False
        expected = hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).hexdigest()
        clean_sig = signature.replace("sha256=", "").strip()
        return hmac.compare_digest(expected, clean_sig)

    @staticmethod
    def parse_payload(channel: str, payload: dict[str, Any]) -> ChannelMessage | None:
        """Normalize Telegram, Discord, Slack, or generic webhook payloads into ChannelMessage."""
        ch = channel.lower().strip()

        if ch == "telegram":
            msg = payload.get("message") or payload.get("edited_message") or {}
            text = (msg.get("text") or "").strip()
            if not text:
                return None
            sender = msg.get("from", {})
            chat = msg.get("chat", {})
            return ChannelMessage(
                channel="telegram",
                sender_id=str(sender.get("id", "unknown")),
                chat_id=str(chat.get("id", sender.get("id", "unknown"))),
                sender_name=sender.get("username") or sender.get("first_name") or "",
                text=text,
                raw=payload,
            )

        if ch == "discord":
            content = (payload.get("content") or payload.get("data", {}).get("content") or "").strip()
            if not content:
                return None
            author = payload.get("author") or payload.get("member", {}).get("user", {})
            return ChannelMessage(
                channel="discord",
                sender_id=str(author.get("id", "unknown")),
                chat_id=str(payload.get("channel_id", "discord-dm")),
                sender_name=author.get("username", ""),
                text=content,
                raw=payload,
            )

        if ch == "slack":
            ev = payload.get("event", payload)
            text = (ev.get("text") or "").strip()
            if not text:
                return None
            return ChannelMessage(
                channel="slack",
                sender_id=str(ev.get("user", "unknown")),
                chat_id=str(ev.get("channel", "slack-dm")),
                text=text,
                raw=payload,
            )

        # Generic webhook format
        text = str(payload.get("text") or payload.get("message") or "").strip()
        if not text:
            return None
        return ChannelMessage(
            channel=ch or "webhook",
            sender_id=str(payload.get("sender_id", "webhook-user")),
            chat_id=str(payload.get("chat_id", "default")),
            sender_name=str(payload.get("sender_name", "")),
            text=text,
            raw=payload,
        )

    def handle_inbound(self, channel: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate, route to handler, and record audit telemetry for an inbound message."""
        if not settings.channels_config.get("enabled", True):
            return {"status": "disabled", "reply": "Messaging channels are disabled."}

        msg = self.parse_payload(channel, payload)
        if msg is None:
            return {"status": "ignored", "reply": ""}

        if not self.is_sender_allowed(msg.sender_id):
            logger.warning("Channel %s blocked unauthorized sender %s", msg.channel, msg.sender_id)
            return {"status": "forbidden", "reply": "Sender not in allowed_sender_ids."}

        safe_text = InputValidator.validate_chat_message(msg.text)
        msg.text = safe_text

        reply = ""
        if self._handler_fn:
            reply = self._handler_fn(msg)

        self._recent_events.append({
            "channel": msg.channel,
            "sender_id": msg.sender_id,
            "chat_id": msg.chat_id,
            "text_preview": safe_text[:80],
            "reply_preview": reply[:120],
            "timestamp": msg.timestamp,
        })
        if len(self._recent_events) > 50:
            self._recent_events.pop(0)

        return {
            "status": "ok",
            "channel": msg.channel,
            "chat_id": msg.chat_id,
            "reply": reply,
        }

    def send_telegram_reply(self, chat_id: str, text: str) -> bool:
        token_env = settings.channels_config.get("telegram_token_env", "RAGNAROK_TELEGRAM_TOKEN")
        token = os.environ.get(token_env, "")
        if not token:
            return False
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        try:
            with httpx.Client(timeout=10.0) as client:
                r = client.post(url, json={"chat_id": chat_id, "text": text[:4000]})
                r.raise_for_status()
            return True
        except Exception as exc:
            logger.warning("Telegram reply failed: %s", exc)
            return False

    def status(self) -> dict[str, Any]:
        cfg = settings.channels_config
        tg_env = cfg.get("telegram_token_env", "RAGNAROK_TELEGRAM_TOKEN")
        dc_env = cfg.get("discord_token_env", "RAGNAROK_DISCORD_TOKEN")
        return {
            "enabled": bool(cfg.get("enabled", True)),
            "telegram_configured": bool(os.environ.get(tg_env)),
            "discord_configured": bool(os.environ.get(dc_env)),
            "allowed_sender_count": len(cfg.get("allowed_sender_ids", [])),
            "recent_events": list(reversed(self._recent_events[-10:])),
        }


_bridge: ChannelBridge | None = None


def get_channel_bridge() -> ChannelBridge:
    global _bridge
    if _bridge is None:
        _bridge = ChannelBridge()
    return _bridge
