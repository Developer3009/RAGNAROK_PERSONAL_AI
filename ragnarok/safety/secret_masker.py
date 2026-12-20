"""
ragnarok/safety/secret_masker.py
────────────────────────────────
Masks credentials, API keys, OTPs, Luhn-checked payment cards, live environment
secrets, and optional PII before logs, audit entries, memory saves, or cloud
LLM calls. Upgraded with OpenUltron redaction parity.
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any

_MASK = "***REDACTED***"

_SECRET_PATTERNS = [
    re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*PRIVATE KEY-----|$)",
        re.DOTALL,
    ),
    re.compile(r"\b(?:sk|rk|pk)-[A-Za-z0-9_-]{16,}"),         # OpenAI / OpenRouter / Stripe
    re.compile(r"\bnvapi-[A-Za-z0-9_-]{20,}"),               # NVIDIA NIM
    re.compile(r"\brm-[A-Za-z0-9_-]{16,}"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|github_pat)_[A-Za-z0-9_]{20,}"),  # GitHub
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),                     # AWS Access Key
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),                # Google API key
    re.compile(r"\bxox[abpr]-[A-Za-z0-9-]{10,}"),            # Slack
    re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,}"),          # Telegram bot token
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),  # JWT
    re.compile(r"gAAAAA[a-zA-Z0-9_\-]{30,}"),                # Fernet ciphertext token
    re.compile(r"(?i)bearer\s+[a-zA-Z0-9_\-\.]{15,}"),
]

_LABELLED_SECRET = re.compile(
    r"(?i)\b(api[_-]?key|secret|password|passcode|passwd|pwd|pin|cvv|cvc|"
    r"access[_-]?token|auth[_-]?token|token|bearer|auth|credentials)"
    r"(\s*(?:is|:|=|-)\s*)['\"]?([^\s'\"]{4,})['\"]?"
)

_OTP_RE = re.compile(
    r"(?i)\b(otp|one[- ]time|verification|security|login|sign[- ]?in|confirmation)"
    r"([^.\n\d]{0,40}?)\b(\d{4,8})\b"
)

_CARD_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")

# Optional PII patterns (used when mask_pii=True for cloud egress)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_SSN_RE = re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+\d{1,3}[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}(?!\d)")

_ENV_SECRET_MARKERS = ("KEY", "TOKEN", "PASSWORD", "SECRET", "_ICS")


def _luhn(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def _env_secret_values() -> list[str]:
    return sorted(
        {
            v.strip()
            for k, v in os.environ.items()
            if any(m in k.upper() for m in _ENV_SECRET_MARKERS) and len(v.strip()) >= 8
        },
        key=len,
        reverse=True,
    )


class SecretMasker:
    """Utility to mask secrets (and optional PII) in text or nested objects."""

    @classmethod
    def mask_text(cls, text: str, *, mask_pii: bool = False) -> str:
        if not text:
            return ""
        result = text

        # 1. Exact values of this process's own secret env vars
        for val in _env_secret_values():
            if val in result:
                result = result.replace(val, _MASK)

        # 2. Vendor prefixes, PEM blocks, JWTs, Fernet, Bearer
        for pat in _SECRET_PATTERNS:
            result = pat.sub(_MASK, result)

        # 3. Labelled secrets ("password: ...", "api_key=...", "PIN is 4821")
        result = _LABELLED_SECRET.sub(lambda m: f"{m.group(1)}={_MASK}", result)

        # 4. OTP / verification codes
        result = _OTP_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}{_MASK}", result)

        # 5. Luhn-validated payment cards
        def _card_repl(m: re.Match[str]) -> str:
            digits = re.sub(r"\D", "", m.group(0))
            return _MASK if 13 <= len(digits) <= 19 and _luhn(digits) else m.group(0)

        result = _CARD_RE.sub(_card_repl, result)

        # 6. Optional PII masking for cloud egress
        if mask_pii:
            result = _SSN_RE.sub("[PII:SSN]", result)
            result = _EMAIL_RE.sub(
                lambda m: m.group(0) if m.group(0).lower().endswith(("@example.com", "@example.org")) else "[PII:EMAIL]",
                result,
            )
            result = _PHONE_RE.sub("[PII:PHONE]", result)

        return result

    @classmethod
    def looks_secret(cls, text: str) -> bool:
        """Return True if `text` contains any recognizable secret, OTP, or card number."""
        if not text:
            return False
        return cls.mask_text(text, mask_pii=False) != text

    @classmethod
    def mask_dict(cls, data: dict[str, Any], *, mask_pii: bool = False) -> dict[str, Any]:
        """Deep copy and mask sensitive keys/values inside dicts and lists."""
        sensitive_keys = {"password", "passwd", "secret", "token", "key", "auth", "credential", "private_key", "api_key", "cvv", "pin"}
        sanitized: dict[str, Any] = {}
        for k, v in data.items():
            k_lower = str(k).lower()
            if any(s in k_lower for s in sensitive_keys):
                sanitized[k] = _MASK
            elif isinstance(v, dict):
                sanitized[k] = cls.mask_dict(v, mask_pii=mask_pii)
            elif isinstance(v, list):
                sanitized[k] = [
                    cls.mask_dict(item, mask_pii=mask_pii)
                    if isinstance(item, dict)
                    else cls.mask_text(item, mask_pii=mask_pii)
                    if isinstance(item, str)
                    else item
                    for item in v
                ]
            elif isinstance(v, str):
                sanitized[k] = cls.mask_text(v, mask_pii=mask_pii)
            else:
                sanitized[k] = v
        return sanitized


class SecretScrubbingFilter(logging.Filter):
    """Logging filter to scrub secrets from any record emitted to logging."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = SecretMasker.mask_text(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = SecretMasker.mask_dict(record.args)
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    SecretMasker.mask_text(str(a)) if isinstance(a, str) else a
                    for a in record.args
                )
        return True
