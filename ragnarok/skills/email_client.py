"""
ragnarok/skills/email_client.py
───────────────────────────────
Live IMAP / SMTP Email Connector for Ragnarok.

Supports:
  - Fetching recent unread/inbox messages over IMAP-SSL (imaplib stdlib)
  - Auto-syncing fetched emails through EmailScheduler into local AgendaDB
  - Sending emails over SMTP-STARTTLS (requires explicit high-risk approval)

Credentials are NEVER stored in code or config.toml; they are read from
environment variables configured under [email] in config.toml.
"""

from __future__ import annotations

import email
import imaplib
import logging
import os
import smtplib
from email.header import decode_header
from email.message import EmailMessage
from typing import Any

from ragnarok.config import settings
from ragnarok.safety.prompt_injection import PromptInjectionDefender
from ragnarok.skills.registry import SkillManifest

logger = logging.getLogger(__name__)

MANIFEST = SkillManifest(
    name="email_client",
    description=(
        "Connect to a real IMAP/SMTP mailbox to fetch recent emails, auto-extract "
        "calendar events/todos into the Agenda, or send an email (requires approval)."
    ),
    risk_level="high",
    required_permissions=["network", "email"],
    parameters={
        "action": {
            "type": "string",
            "description": "'fetch_inbox', 'sync_agenda', or 'send'.",
            "enum": ["fetch_inbox", "sync_agenda", "send"],
        },
        "limit": {
            "type": "integer",
            "description": "Max recent emails to fetch (default 5, max 20).",
        },
        "to": {
            "type": "string",
            "description": "Recipient email address (for action='send').",
        },
        "subject": {
            "type": "string",
            "description": "Email subject (for action='send').",
        },
        "body": {
            "type": "string",
            "description": "Email body text (for action='send').",
        },
    },
    required=["action"],
)


def _decode_hdr(raw_val: str | None) -> str:
    if not raw_val:
        return ""
    parts = decode_header(raw_val)
    decoded: list[str] = []
    for chunk, charset in parts:
        if isinstance(chunk, bytes):
            decoded.append(chunk.decode(charset or "utf-8", errors="replace"))
        else:
            decoded.append(str(chunk))
    return "".join(decoded)


def _get_credentials() -> tuple[str, str, dict[str, Any]]:
    cfg = settings.email_config
    user = os.environ.get(cfg.get("username_env", "RAGNAROK_EMAIL_USER"), "")
    pwd = os.environ.get(cfg.get("password_env", "RAGNAROK_EMAIL_PASSWORD"), "")
    return user, pwd, cfg


def fetch_recent_emails(limit: int = 5) -> list[dict[str, str]]:
    """Fetch recent messages from IMAP INBOX."""
    user, pwd, cfg = _get_credentials()
    host = cfg.get("imap_host", "")
    port = int(cfg.get("imap_port", 993))
    if not host or not user or not pwd:
        raise RuntimeError(
            "Email IMAP not configured. Set [email].imap_host in config.toml and "
            "RAGNAROK_EMAIL_USER / RAGNAROK_EMAIL_PASSWORD env vars."
        )

    results: list[dict[str, str]] = []
    with imaplib.IMAP4_SSL(host, port) as client:
        client.login(user, pwd)
        client.select("INBOX")
        status, data = client.search(None, "ALL")
        if status != "OK" or not data or not data[0]:
            return []
        ids = data[0].split()[-max(1, min(limit, 20)):]
        for msg_id in reversed(ids):
            _, msg_data = client.fetch(msg_id, "(RFC822)")
            if not msg_data or not isinstance(msg_data[0], tuple):
                continue
            msg = email.message_from_bytes(msg_data[0][1])
            body_text = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        payload = part.get_payload(decode=True)
                        if payload:
                            body_text = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                            break
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body_text = payload.decode(msg.get_content_charset() or "utf-8", errors="replace")

            results.append({
                "from": _decode_hdr(msg.get("From")),
                "subject": _decode_hdr(msg.get("Subject")),
                "date": str(msg.get("Date") or ""),
                "body": body_text.strip()[:2000],
            })
    return results


def send_email(to_addr: str, subject: str, body: str) -> str:
    """Send an email via SMTP-STARTTLS."""
    user, pwd, cfg = _get_credentials()
    host = cfg.get("smtp_host", "")
    port = int(cfg.get("smtp_port", 587))
    if not host or not user or not pwd:
        raise RuntimeError(
            "Email SMTP not configured. Set [email].smtp_host in config.toml and "
            "RAGNAROK_EMAIL_USER / RAGNAROK_EMAIL_PASSWORD env vars."
        )

    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(user, pwd)
        server.send_message(msg)
    return f"Email sent to {to_addr} with subject '{subject}'."


def run(args: dict[str, Any]) -> str:
    action = str(args.get("action") or "fetch_inbox").lower().strip()
    limit = int(args.get("limit", 5))

    try:
        if action == "fetch_inbox":
            emails = fetch_recent_emails(limit=limit)
            if not emails:
                return "INBOX is empty."
            formatted = "\n\n---\n\n".join(
                f"From: {e['from']}\nSubject: {e['subject']}\nDate: {e['date']}\n{e['body'][:500]}"
                for e in emails
            )
            return PromptInjectionDefender.wrap_untrusted(formatted, source="imap_inbox")

        if action == "sync_agenda":
            from ragnarok.agent.email_scheduler import EmailScheduler
            emails = fetch_recent_emails(limit=limit)
            total_events = 0
            total_todos = 0
            for e in emails:
                raw_text = f"Subject: {e['subject']}\nFrom: {e['from']}\nDate: {e['date']}\n\n{e['body']}"
                res = EmailScheduler.parse_and_schedule(raw_text)
                total_events += res.get("added_events_count", 0)
                total_todos += res.get("added_todos_count", 0)
            return f"Synced {len(emails)} inbox emails -> added {total_events} calendar event(s) and {total_todos} todo(s)."

        if action == "send":
            to_addr = str(args.get("to") or "").strip()
            subject = str(args.get("subject") or "").strip()
            body = str(args.get("body") or "").strip()
            if not to_addr or not subject:
                return "Error: 'to' and 'subject' are required to send an email."
            return send_email(to_addr, subject, body)

        return f"Error: Unknown email_client action '{action}'."
    except Exception as exc:
        return f"Email Client Error: {exc}"
