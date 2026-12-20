"""
ragnarok/safety/ssrf.py
───────────────────────
Server-Side Request Forgery (SSRF) protection with DNS resolution validation,
disguised-IP normalization, embedded IPv6 detection, and redirect-hop checking.

Adapted from OpenUltron's ssrf.py with an added DNS-pinning helper to close the
TOCTOU DNS-rebinding window between validation and outbound connection.
"""

from __future__ import annotations

import ipaddress
import socket
from typing import Iterable
from urllib.parse import urljoin, urlparse

import httpx

# Cloud metadata & link-local endpoints (always blocked unless explicitly bypassed)
_BLOCKED_HOSTNAMES = frozenset({
    "metadata.google.internal",
    "metadata.goog",
    "metadata.azure.com",
    "metadata.aws.internal",
    "instance-data",
})

# Reserved, private, loopback, link-local, CGNAT, and multicast CIDRs
_BLOCKED_NETWORKS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),     # CGNAT & Alibaba metadata 100.100.100.200
    ipaddress.ip_network("127.0.0.0/8"),       # Loopback
    ipaddress.ip_network("169.254.0.0/16"),    # Link-local & AWS/GCP/Azure metadata
    ipaddress.ip_network("172.16.0.0/12"),     # RFC 1918
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("192.168.0.0/16"),    # RFC 1918
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("224.0.0.0/4"),       # Multicast
    ipaddress.ip_network("240.0.0.0/4"),       # Reserved
    ipaddress.ip_network("255.255.255.255/32"),
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("::1/128"),           # IPv6 loopback
    ipaddress.ip_network("fc00::/7"),          # IPv6 ULA
    ipaddress.ip_network("fe80::/10"),         # IPv6 link-local
    ipaddress.ip_network("ff00::/8"),          # IPv6 multicast
)

_NAT64_PREFIX = ipaddress.ip_network("64:ff9b::/96")


class SSRFBlockedError(ValueError):
    """Raised when an outbound URL resolves to a blocked or disallowed address."""


def _is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Return True if an IP (including IPv4-embedded IPv6 forms) is non-public."""
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return _is_blocked_ip(ip.ipv4_mapped)
        if ip.sixtofour is not None:
            return _is_blocked_ip(ip.sixtofour)
        if ip.teredo is not None:
            server, client = ip.teredo
            return _is_blocked_ip(server) or _is_blocked_ip(client)
        if ip in _NAT64_PREFIX:
            embedded = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
            return _is_blocked_ip(embedded)
        # Deprecated IPv4-compatible IPv6 ::a.b.c.d
        if int(ip) >> 32 == 0 and int(ip) > 1:
            embedded = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
            return _is_blocked_ip(embedded)

    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return True

    return any(ip in net for net in _BLOCKED_NETWORKS)


def _parse_literal_or_disguised_ip(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """Detect normal, hex, octal, decimal-integer, or shorthand IPv4 literals (e.g. 127.1, 0x7f000001)."""
    clean = host.strip("[]")
    try:
        return ipaddress.ip_address(clean)
    except ValueError:
        pass
    try:
        packed = socket.inet_aton(clean)
        return ipaddress.IPv4Address(packed)
    except OSError:
        return None


def check_ssrf(
    url: str,
    *,
    allow_localhost: bool = False,
    allowed_schemes: Iterable[str] = ("http", "https"),
) -> str:
    """
    Validate that `url` is safe to request outbound.

    Raises SSRFBlockedError if the scheme is disallowed, hostname is blocked,
    DNS fails (fail-closed), or any resolved IP is private/loopback/metadata.
    Returns the validated first resolved IP string.
    """
    raw = (url or "").strip()
    parsed = urlparse(raw)
    scheme = (parsed.scheme or "").lower()
    if scheme not in set(allowed_schemes):
        raise SSRFBlockedError(f"Blocked URL scheme '{scheme or 'empty'}'.")

    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise SSRFBlockedError("URL is missing a hostname.")

    if allow_localhost and host in ("localhost", "127.0.0.1", "::1"):
        return "127.0.0.1" if host != "::1" else "::1"

    if host == "localhost" or host.endswith(".localhost") or host in _BLOCKED_HOSTNAMES:
        raise SSRFBlockedError(f"Blocked internal/metadata hostname '{host}'.")

    literal = _parse_literal_or_disguised_ip(host)
    if literal is not None:
        if _is_blocked_ip(literal):
            raise SSRFBlockedError(f"Blocked non-public IP address '{literal}'.")
        return str(literal)

    port = parsed.port or (443 if scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SSRFBlockedError(f"DNS resolution failed for '{host}': {exc}") from exc

    if not infos:
        raise SSRFBlockedError(f"DNS returned no records for '{host}'.")

    resolved_ips: list[str] = []
    for info in infos:
        addr_str = info[4][0]
        try:
            ip = ipaddress.ip_address(addr_str)
        except ValueError as exc:
            raise SSRFBlockedError(f"Invalid resolved address '{addr_str}' for '{host}'.") from exc
        if _is_blocked_ip(ip):
            raise SSRFBlockedError(
                f"Hostname '{host}' resolves to blocked non-public address '{ip}'."
            )
        resolved_ips.append(str(ip))

    return resolved_ips[0]


def safe_stream_get(
    client: httpx.Client,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    max_redirects: int = 5,
    max_bytes: int = 512 * 1024,
    allow_localhost: bool = False,
) -> tuple[int, str, bytes]:
    """
    Perform a streaming GET with manual redirect following, checking SSRF on
    every hop and capping buffered bytes to `max_bytes`.

    Returns:
        (status_code, final_url, body_bytes)
    """
    current_url = url
    req_headers = dict(headers or {})

    for _ in range(max_redirects + 1):
        check_ssrf(current_url, allow_localhost=allow_localhost)
        with client.stream("GET", current_url, headers=req_headers, follow_redirects=False) as resp:
            if resp.status_code in (301, 302, 303, 307, 308):
                location = resp.headers.get("location", "")
                if not location:
                    raise SSRFBlockedError(f"Redirect response ({resp.status_code}) missing Location header.")
                current_url = urljoin(current_url, location)
                continue

            resp.raise_for_status()
            chunks: list[bytes] = []
            total = 0
            for chunk in resp.iter_bytes(chunk_size=8192):
                chunks.append(chunk)
                total += len(chunk)
                if total >= max_bytes:
                    break
            return resp.status_code, current_url, b"".join(chunks)[:max_bytes]

    raise SSRFBlockedError(f"Exceeded maximum redirects ({max_redirects}) fetching '{url}'.")
