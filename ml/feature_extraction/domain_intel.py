"""Domain and network intelligence extraction with graceful fallback.

Never interprets missing external data (WHOIS, DNS, SSL) as proof of malicious activity.
"""

from __future__ import annotations

import asyncio
import ipaddress
import socket
import ssl
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

import dns.resolver
import whois

DOMAIN_FEATURE_NAMES: list[str] = [
    "dns_resolved",
    "has_mx_record",
    "ssl_valid",
    "ssl_days_to_expiry",
    "whois_available",
    "domain_age_days",
]


def _is_public_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
        return not (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        )
    except ValueError:
        return False


def resolve_dns_sync(host: str, timeout: float = 2.0) -> dict[str, Any]:
    """Resolve A/AAAA and MX records safely."""
    result: dict[str, Any] = {
        "dns_resolved": False,
        "resolved_ips": [],
        "all_ips_public": True,
        "has_mx_record": False,
        "status": "unavailable",
    }
    if not host:
        return result

    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout
    resolver.timeout = timeout

    ips: list[str] = []
    for rtype in ("A", "AAAA"):
        try:
            answers = resolver.resolve(host, rtype)
            for rdata in answers:
                ip_val = rdata.to_text()
                ips.append(ip_val)
        except Exception:
            continue

    if ips:
        result["dns_resolved"] = True
        result["resolved_ips"] = ips[:10]
        result["all_ips_public"] = all(_is_public_ip(ip) for ip in ips)
        result["status"] = "resolved"
    else:
        result["status"] = "unresolved"

    try:
        mx_answers = resolver.resolve(host, "MX")
        result["has_mx_record"] = len(mx_answers) > 0
    except Exception:
        result["has_mx_record"] = False

    return result


def inspect_ssl_sync(host: str, port: int = 443, timeout: float = 3.0) -> dict[str, Any]:
    """Inspect TLS certificate validity and expiry without executing any content."""
    result: dict[str, Any] = {
        "ssl_checked": False,
        "ssl_valid": False,
        "ssl_days_to_expiry": None,
        "ssl_issuer": None,
        "ssl_subject": None,
        "status": "unavailable",
    }
    if not host:
        return result

    try:
        # Resolve first and block non-public IPs (SSRF protection)
        addr_info = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        ips = [info[4][0] for info in addr_info]
        if not ips or not all(_is_public_ip(ip) for ip in ips):
            result["status"] = "blocked_non_public_ip"
            return result

        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
                result["ssl_checked"] = True
                result["ssl_valid"] = True
                result["status"] = "valid"
                if cert:
                    not_after = cert.get("notAfter")
                    if not_after:
                        exp_dt = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(
                            tzinfo=timezone.utc
                        )
                        days = (exp_dt - datetime.now(timezone.utc)).days
                        result["ssl_days_to_expiry"] = int(days)
                    issuer = dict(x[0] for x in cert.get("issuer", ()))
                    subject = dict(x[0] for x in cert.get("subject", ()))
                    result["ssl_issuer"] = issuer.get("organizationName") or issuer.get("commonName")
                    result["ssl_subject"] = subject.get("commonName")
    except ssl.SSLCertVerificationError as exc:
        result["ssl_checked"] = True
        result["ssl_valid"] = False
        result["status"] = f"invalid_cert: {exc.reason}"
    except Exception:
        result["status"] = "unavailable"

    return result


def lookup_whois_sync(host: str) -> dict[str, Any]:
    """Lookup WHOIS domain age with graceful fallback when unavailable."""
    result: dict[str, Any] = {
        "whois_available": False,
        "domain_age_days": None,
        "registrar": None,
        "creation_date": None,
        "status": "unavailable",
    }
    if not host:
        return result

    try:
        w = whois.whois(host)
        cdate = w.creation_date
        if isinstance(cdate, list):
            cdate = cdate[0]
        if isinstance(cdate, datetime):
            if cdate.tzinfo is None:
                cdate = cdate.replace(tzinfo=timezone.utc)
            age_days = max(0, (datetime.now(timezone.utc) - cdate).days)
            result["whois_available"] = True
            result["domain_age_days"] = int(age_days)
            result["creation_date"] = cdate.isoformat()
            result["registrar"] = str(w.registrar) if getattr(w, "registrar", None) else None
            result["status"] = "available"
    except Exception:
        result["status"] = "unavailable"

    return result


async def gather_domain_intelligence(url: str, perform_network_lookups: bool = True) -> dict[str, Any]:
    """Gather DNS, SSL, and WHOIS intelligence asynchronously with timeouts."""
    parsed = urlparse(url if url.startswith(("http://", "https://")) else f"http://{url}")
    host = (parsed.hostname or "").lower()

    if not perform_network_lookups or not host:
        return {
            "host": host,
            "dns": {"dns_resolved": False, "resolved_ips": [], "all_ips_public": True, "has_mx_record": False, "status": "skipped"},
            "ssl": {"ssl_checked": False, "ssl_valid": False, "ssl_days_to_expiry": None, "ssl_issuer": None, "status": "skipped"},
            "whois": {"whois_available": False, "domain_age_days": None, "registrar": None, "status": "skipped"},
        }

    dns_task = asyncio.to_thread(resolve_dns_sync, host)
    ssl_task = asyncio.to_thread(inspect_ssl_sync, host) if parsed.scheme == "https" else asyncio.sleep(0, result={"ssl_checked": False, "ssl_valid": False, "ssl_days_to_expiry": None, "ssl_issuer": None, "status": "not_https"})
    whois_task = asyncio.to_thread(lookup_whois_sync, host)

    try:
        dns_res, ssl_res, whois_res = await asyncio.wait_for(
            asyncio.gather(dns_task, ssl_task, whois_task),
            timeout=6.0,
        )
    except asyncio.TimeoutError:
        dns_res = {"dns_resolved": False, "resolved_ips": [], "all_ips_public": True, "has_mx_record": False, "status": "timeout"}
        ssl_res = {"ssl_checked": False, "ssl_valid": False, "ssl_days_to_expiry": None, "ssl_issuer": None, "status": "timeout"}
        whois_res = {"whois_available": False, "domain_age_days": None, "registrar": None, "status": "timeout"}

    return {
        "host": host,
        "dns": dns_res,
        "ssl": ssl_res,
        "whois": whois_res,
    }


def domain_intel_to_features(intel: dict[str, Any]) -> dict[str, float]:
    """Convert domain intelligence into numeric features with explicit availability flags."""
    dns = intel.get("dns", {})
    ssl_info = intel.get("ssl", {})
    whois_info = intel.get("whois", {})

    return {
        "dns_resolved": float(1 if dns.get("dns_resolved") else 0),
        "has_mx_record": float(1 if dns.get("has_mx_record") else 0),
        "ssl_valid": float(1 if ssl_info.get("ssl_valid") else 0),
        "ssl_days_to_expiry": float(ssl_info.get("ssl_days_to_expiry") or 0),
        "whois_available": float(1 if whois_info.get("whois_available") else 0),
        "domain_age_days": float(whois_info.get("domain_age_days") or 0),
    }
