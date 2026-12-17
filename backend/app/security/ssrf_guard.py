"""SSRF, DNS rebinding, and internal-network protection for URL fetching."""

from __future__ import annotations

import ipaddress
import socket
from typing import Tuple
from urllib.parse import urlparse

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "metadata.goog",
    "169.254.169.254",
    "100.100.100.200",
}

ALLOWED_SCHEMES = {"http", "https"}


class SSRFBlockedError(ValueError):
    """Raised when a URL resolves to or targets a forbidden internal destination."""


def is_ip_allowed(ip_str: str) -> bool:
    """Return True only if ip_str is a globally routable public IP address."""
    try:
        ip_obj = ipaddress.ip_address(ip_str.split("%")[0])
    except ValueError:
        return False

    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
        or not ip_obj.is_global
    ):
        return False

    # Explicit cloud metadata & CGNAT ranges
    if isinstance(ip_obj, ipaddress.IPv4Address):
        if ip_obj in ipaddress.ip_network("100.64.0.0/10"):
            return False
        if ip_obj in ipaddress.ip_network("169.254.0.0/16"):
            return False

    return True


def validate_url_and_resolve(url: str) -> Tuple[str, list[str]]:
    """Validate URL scheme, hostname, and all resolved IPs against SSRF rules.

    Returns (normalized_url, list_of_public_ips).
    Raises SSRFBlockedError if the target is unsafe.
    """
    if not url or not isinstance(url, str):
        raise SSRFBlockedError("Empty or invalid URL.")

    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise SSRFBlockedError(f"Disallowed URL scheme: {parsed.scheme!r}")

    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise SSRFBlockedError("Missing hostname in URL.")

    if host in BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
        raise SSRFBlockedError(f"Blocked internal/metadata hostname: {host}")

    # Direct IP literal check
    try:
        ip_literal = ipaddress.ip_address(host.strip("[]"))
        if not is_ip_allowed(str(ip_literal)):
            raise SSRFBlockedError(f"Blocked non-public IP literal: {ip_literal}")
        return url.strip(), [str(ip_literal)]
    except ValueError:
        pass

    # DNS resolution check (prevents DNS rebinding to private IPs at validation time)
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    try:
        addr_info = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SSRFBlockedError(f"DNS resolution failed for {host}: {exc}") from exc

    resolved_ips = sorted({info[4][0] for info in addr_info if info[4]})
    if not resolved_ips:
        raise SSRFBlockedError(f"No IP addresses resolved for {host}")

    for ip_str in resolved_ips:
        if not is_ip_allowed(ip_str):
            raise SSRFBlockedError(f"Hostname {host} resolved to forbidden IP {ip_str}")

    return url.strip(), resolved_ips
