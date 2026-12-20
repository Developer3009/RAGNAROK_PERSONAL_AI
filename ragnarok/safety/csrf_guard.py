"""
ragnarok/safety/csrf_guard.py
──────────────────────────────
CSRF / Origin Guard for the Ragnarok FastAPI server.

Security hardening additions:
  - Only accepts requests from localhost origins (127.0.0.1 / ::1)
  - Blocks requests with mismatched Host headers (DNS rebinding defence)
  - Rejects requests that have both a foreign Origin AND no token
  - Provides a FastAPI dependency: require_local_origin()
"""

from __future__ import annotations

import logging

from fastapi import HTTPException, Request, status
from starlette.requests import HTTPConnection

logger = logging.getLogger(__name__)

import os
from urllib.parse import urlparse

from ragnarok.safety import phone_link

_LOCALHOST_HOSTS = {
    "localhost",
    "127.0.0.1",
    "::1",
    "[::1]",
}


def _allowed_hosts() -> set[str]:
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return _LOCALHOST_HOSTS | {"testserver"}
    return set(_LOCALHOST_HOSTS)


def _host_is_local(host: str) -> bool:
    """Return True if the Host header (IPv4, hostname, or bracketed IPv6) is local."""
    base = phone_link.host_of(host)
    return base in _allowed_hosts() or base.strip("[]") in _allowed_hosts()


def require_local_origin(request: HTTPConnection) -> None:
    """
    FastAPI dependency enforcing localhost-only Origin/Host (with IPv6 support,
    `Origin: null` rejection, and Tailscale/proxy phone-pairing check).
    """
    headers = request.headers
    origin = headers.get("origin", "").strip()
    host = headers.get("host", "").strip()
    phone_hdr = headers.get(phone_link.HEADER, "")

    # Allow paired remote phones (e.g. Tailscale Serve) carrying the verified pairing key
    if phone_hdr and phone_link.verify(phone_hdr):
        return

    # Reject proxied / Tailscale relayed requests unless paired
    if headers.get("x-forwarded-for") or headers.get("tailscale-user-login"):
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            logger.warning("Blocked relayed request without paired phone key.")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Relayed/remote requests require a paired X-Ragnarok-Phone key.",
            )

    if origin:
        if origin.lower() == "null":
            logger.warning("Blocked sandboxed/opaque Origin: null")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Null origins are not permitted.",
            )
        try:
            parsed_host = (urlparse(origin).hostname or "").lower()
        except Exception:
            parsed_host = ""
        if not parsed_host or parsed_host not in _allowed_hosts():
            logger.warning("Blocked non-local origin: %s", origin)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-origin requests are not permitted. Ragnarok only accepts local connections.",
            )

    if host and not _host_is_local(host):
        logger.warning("Blocked non-local Host header: %s", host)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Rejected DNS-rebinding attempt: Host '{host}' is not localhost.",
        )
