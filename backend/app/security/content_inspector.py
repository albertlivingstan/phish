"""SSRF-hardened, non-executing static website content inspector (Opt-In)."""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.security.ssrf_guard import SSRFBlockedError, validate_url_and_resolve

logger = logging.getLogger("content_inspector")

SUSPICIOUS_JS_PATTERNS = [
    ("eval_call", re.compile(r"\beval\s*\(", re.IGNORECASE)),
    ("document_write", re.compile(r"document\.write\s*\(", re.IGNORECASE)),
    ("base64_atob", re.compile(r"\batob\s*\(", re.IGNORECASE)),
    ("from_char_code", re.compile(r"String\.fromCharCode\s*\(", re.IGNORECASE)),
    ("js_redirect", re.compile(r"(window|document)\.location(\.href)?\s*=", re.IGNORECASE)),
    ("right_click_disable", re.compile(r"oncontextmenu\s*=\s*['\"]return false", re.IGNORECASE)),
]


async def inspect_website_content_safe(
    url: str,
    timeout_seconds: float = 5.0,
    max_bytes: int = 524288,
    max_redirects: int = 3,
) -> dict[str, Any]:
    """Fetch and statically parse HTML without executing JS or submitting forms.

    Validates every redirect hop against SSRF rules before connecting.
    """
    result: dict[str, Any] = {
        "performed": False,
        "status": "skipped",
        "error": None,
        "final_url": url,
        "redirect_count": 0,
        "domain_mismatch": False,
        "http_status": None,
        "form_count": 0,
        "password_form_count": 0,
        "external_form_actions": [],
        "hidden_iframe_count": 0,
        "suspicious_js_patterns": [],
        "content_risk_flags": [],
        "limitations": (
            "Static HTML inspection only; JavaScript is never executed, forms are never submitted, "
            "and dynamic client-rendered DOM elements are not evaluated."
        ),
    }

    current_url = url.strip()
    initial_host = (urlparse(current_url).hostname or "").lower()
    redirects = 0

    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(timeout_seconds),
            follow_redirects=False,
            verify=True,
            headers={"User-Agent": "PhishGuardAI-StaticInspector/1.0"},
        ) as client:
            response: httpx.Response | None = None
            for _ in range(max_redirects + 1):
                validate_url_and_resolve(current_url)
                async with client.stream("GET", current_url) as resp:
                    if resp.status_code in (301, 302, 303, 307, 308) and "location" in resp.headers:
                        redirects += 1
                        if redirects > max_redirects:
                            result["status"] = "too_many_redirects"
                            result["redirect_count"] = redirects
                            result["content_risk_flags"].append("excessive_redirects")
                            return result
                        next_url = urljoin(current_url, resp.headers["location"])
                        current_url = next_url
                        continue

                    # Read bounded body
                    chunks: list[bytes] = []
                    total = 0
                    async for chunk in resp.aiter_bytes():
                        total += len(chunk)
                        if total > max_bytes:
                            chunks.append(chunk[: max(0, max_bytes - (total - len(chunk)))])
                            result["content_risk_flags"].append("oversized_response_truncated")
                            break
                        chunks.append(chunk)

                    raw_body = b"".join(chunks)
                    response = resp
                    break

            if response is None:
                result["status"] = "no_response"
                return result

            result["performed"] = True
            result["status"] = "completed"
            result["http_status"] = response.status_code
            result["final_url"] = current_url
            result["redirect_count"] = redirects

            final_host = (urlparse(current_url).hostname or "").lower()
            if initial_host and final_host and initial_host != final_host:
                result["domain_mismatch"] = True
                result["content_risk_flags"].append("redirect_domain_mismatch")

            content_type = response.headers.get("content-type", "").lower()
            if "html" not in content_type and "text" not in content_type:
                result["status"] = f"non_html_content ({content_type})"
                return result

            html = raw_body.decode("utf-8", errors="replace")
            soup = BeautifulSoup(html, "lxml")

            # Inspect forms
            forms = soup.find_all("form")
            result["form_count"] = len(forms)
            pwd_forms = 0
            ext_actions: list[str] = []
            for form in forms:
                if form.find("input", {"type": re.compile(r"password", re.I)}):
                    pwd_forms += 1
                action = (form.get("action") or "").strip()
                if action.startswith(("http://", "https://")):
                    action_host = (urlparse(action).hostname or "").lower()
                    if action_host and final_host and action_host != final_host:
                        ext_actions.append(action)

            result["password_form_count"] = pwd_forms
            result["external_form_actions"] = ext_actions[:10]
            if pwd_forms > 0:
                result["content_risk_flags"].append("credential_password_form_detected")
            if ext_actions:
                result["content_risk_flags"].append("external_form_submission_target")

            # Inspect hidden iframes
            hidden_iframes = 0
            for iframe in soup.find_all("iframe"):
                style = (iframe.get("style") or "").replace(" ", "").lower()
                w = str(iframe.get("width") or "").strip()
                h = str(iframe.get("height") or "").strip()
                if "display:none" in style or "visibility:hidden" in style or w == "0" or h == "0":
                    hidden_iframes += 1
            result["hidden_iframe_count"] = hidden_iframes
            if hidden_iframes > 0:
                result["content_risk_flags"].append("hidden_iframe_detected")

            # Inspect static script text (never executed)
            script_text = "\n".join(s.get_text() or "" for s in soup.find_all("script"))
            js_hits = [name for name, pat in SUSPICIOUS_JS_PATTERNS if pat.search(script_text)]
            result["suspicious_js_patterns"] = js_hits
            if len(js_hits) >= 2:
                result["content_risk_flags"].append("multiple_suspicious_js_patterns")

    except SSRFBlockedError as exc:
        result["status"] = "blocked_ssrf"
        result["error"] = str(exc)
        result["content_risk_flags"].append("ssrf_blocked_target")
    except httpx.TimeoutException:
        result["status"] = "timeout"
        result["error"] = f"Request timed out after {timeout_seconds}s"
    except Exception as exc:
        result["status"] = "fetch_error"
        result["error"] = str(exc)

    return result
