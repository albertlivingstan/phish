"""Threat Intelligence service integrating Google Safe Browsing, VirusTotal, and OpenPhish."""

from __future__ import annotations

import base64
import hashlib
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from app.core.config import PROJECT_ROOT, get_settings

logger = logging.getLogger("threat_intel")

_openphish_cache: set[str] = set()
_openphish_last_loaded: float = 0.0


async def _load_openphish_feed(feed_url: str) -> tuple[set[str], str]:
    global _openphish_cache, _openphish_last_loaded
    now = time.time()
    if _openphish_cache and (now - _openphish_last_loaded) < 3600:
        return _openphish_cache, "cached"

    # Try local dataset copy first for instant availability, then live feed
    local_feed = PROJECT_ROOT / "ml" / "datasets" / "raw" / "openphish_feed.txt"
    urls: set[str] = set()
    status = "unavailable"

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(feed_url, headers={"User-Agent": "PhishGuardAI/1.0"})
            if resp.status_code == 200:
                urls = {ln.strip().lower() for ln in resp.text.splitlines() if ln.strip().startswith("http")}
                status = "live_feed"
    except Exception as exc:
        logger.debug("Live OpenPhish fetch failed: %s", exc)

    if not urls and local_feed.exists():
        urls = {
            ln.strip().lower()
            for ln in local_feed.read_text(encoding="utf-8").splitlines()
            if ln.strip().startswith("http")
        }
        status = "local_snapshot"

    if urls:
        _openphish_cache = urls
        _openphish_last_loaded = now

    return _openphish_cache, status


async def check_google_safe_browsing(url: str, api_key: str) -> dict[str, Any]:
    if not api_key:
        return {
            "provider": "Google Safe Browsing",
            "configured": False,
            "matched": False,
            "status": "unconfigured_fallback",
            "details": "GOOGLE_SAFE_BROWSING_API_KEY not set; provider skipped safely.",
        }

    endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={api_key}"
    payload = {
        "client": {"clientId": "phishguard-ai", "clientVersion": "1.0.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(endpoint, json=payload)
            resp.raise_for_status()
            data = resp.json()
            matches = data.get("matches", [])
            return {
                "provider": "Google Safe Browsing",
                "configured": True,
                "matched": len(matches) > 0,
                "status": "checked",
                "threat_types": [m.get("threatType") for m in matches],
                "details": f"{len(matches)} threat match(es)" if matches else "No threat matches",
            }
    except Exception as exc:
        return {
            "provider": "Google Safe Browsing",
            "configured": True,
            "matched": False,
            "status": "error",
            "details": str(exc),
        }


async def check_virustotal(url: str, api_key: str) -> dict[str, Any]:
    if not api_key:
        return {
            "provider": "VirusTotal",
            "configured": False,
            "matched": False,
            "status": "unconfigured_fallback",
            "details": "VIRUSTOTAL_API_KEY not set; provider skipped safely.",
        }

    url_id = base64.urlsafe_b64encode(url.encode("utf-8")).decode("utf-8").strip("=")
    endpoint = f"https://www.virustotal.com/api/v3/urls/{url_id}"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(endpoint, headers={"x-apikey": api_key})
            if resp.status_code == 404:
                return {
                    "provider": "VirusTotal",
                    "configured": True,
                    "matched": False,
                    "status": "not_found",
                    "details": "URL not previously indexed in VirusTotal.",
                }
            resp.raise_for_status()
            attrs = resp.json().get("data", {}).get("attributes", {})
            stats = attrs.get("last_analysis_stats", {})
            malicious = int(stats.get("malicious", 0))
            suspicious = int(stats.get("suspicious", 0))
            return {
                "provider": "VirusTotal",
                "configured": True,
                "matched": (malicious + suspicious) > 0,
                "status": "checked",
                "malicious_votes": malicious,
                "suspicious_votes": suspicious,
                "details": f"malicious={malicious}, suspicious={suspicious}",
            }
    except Exception as exc:
        return {
            "provider": "VirusTotal",
            "configured": True,
            "matched": False,
            "status": "error",
            "details": str(exc),
        }


async def lookup_threat_intelligence(url: str, db: Any = None) -> dict[str, Any]:
    """Query configured threat intelligence providers with MongoDB caching."""
    settings = get_settings()
    norm_url = url.strip().lower()
    url_hash = hashlib.sha256(norm_url.encode("utf-8")).hexdigest()
    now_dt = datetime.now(timezone.utc)

    # Check cache in MongoDB if available
    if db is not None:
        cached = await db["threat_intelligence"].find_one({"url_hash": url_hash}, {"_id": 0})
        if cached:
            checked_at = cached.get("checked_at")
            if isinstance(checked_at, datetime):
                if checked_at.tzinfo is None:
                    checked_at = checked_at.replace(tzinfo=timezone.utc)
                if (now_dt - checked_at).total_seconds() < settings.THREAT_INTEL_CACHE_TTL_SECONDS:
                    cached["cached"] = True
                    cached["checked_at"] = checked_at.isoformat()
                    return cached

    feed_urls, feed_status = await _load_openphish_feed(settings.OPENPHISH_FEED_URL)
    openphish_matched = norm_url in feed_urls
    openphish_res = {
        "provider": "OpenPhish",
        "configured": True,
        "matched": openphish_matched,
        "status": feed_status,
        "feed_size": len(feed_urls),
        "details": "Matched active OpenPhish feed" if openphish_matched else "Not in OpenPhish feed",
    }

    gsb_res = await check_google_safe_browsing(url, settings.GOOGLE_SAFE_BROWSING_API_KEY)
    vt_res = await check_virustotal(url, settings.VIRUSTOTAL_API_KEY)

    providers = [openphish_res, gsb_res, vt_res]
    matches = [p["provider"] for p in providers if p.get("matched")]

    record = {
        "url_hash": url_hash,
        "url": url,
        "checked_at": now_dt,
        "matches": matches,
        "providers": providers,
        "cached": False,
    }

    if db is not None:
        await db["threat_intelligence"].update_one(
            {"url_hash": url_hash},
            {"$set": record},
            upsert=True,
        )

    record["checked_at"] = now_dt.isoformat()
    return record
