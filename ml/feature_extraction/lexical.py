"""Deterministic lexical feature extraction for URLs."""

from __future__ import annotations

import ipaddress
import math
import re
from collections import Counter
from typing import Any
from urllib.parse import parse_qs, urlparse

import numpy as np
import pandas as pd
import tldextract

# Offline-safe tldextract instance (uses bundled PSL snapshot, no network calls)
_TLD_EXTRACT = tldextract.TLDExtract(suffix_list_urls=())

SUSPICIOUS_KEYWORDS = (
    "login",
    "signin",
    "verify",
    "secure",
    "account",
    "update",
    "bank",
    "paypal",
    "confirm",
    "password",
    "wallet",
    "crypto",
    "suspend",
    "urgent",
    "auth",
    "billing",
    "webscr",
    "recover",
)

SUSPICIOUS_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "click", "work", "zip",
    "mov", "buzz", "club", "icu", "cam", "rest", "fit", "support",
}

SPECIAL_CHARS_RE = re.compile(r"[@?=&%_~!$+,;]")

LEXICAL_FEATURE_NAMES: list[str] = [
    "url_length",
    "domain_length",
    "num_subdomains",
    "num_dots",
    "num_hyphens",
    "num_special_chars",
    "has_ip_address",
    "suspicious_keyword_count",
    "url_entropy",
    "domain_entropy",
    "path_length",
    "query_param_count",
    "is_https",
    "is_punycode",
    "digit_ratio",
    "letter_ratio",
    "has_at_symbol",
    "has_double_slash_in_path",
    "tld_length",
    "is_suspicious_tld",
]


def shannon_entropy(text: str) -> float:
    """Compute Shannon entropy in bits per character."""
    if not text:
        return 0.0
    counts = Counter(text)
    length = len(text)
    return float(-sum((c / length) * math.log2(c / length) for c in counts.values()))


def _is_ip_host(host: str) -> int:
    if not host:
        return 0
    clean = host.split(":")[0].strip("[]")
    try:
        ipaddress.ip_address(clean)
        return 1
    except ValueError:
        return 0


def extract_lexical_features(url: str) -> dict[str, float]:
    """Extract 20 deterministic lexical features from a single URL."""
    raw = (url or "").strip()
    if not raw.startswith(("http://", "https://")):
        raw = "http://" + raw

    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    query = parsed.query or ""

    ext = _TLD_EXTRACT(host)
    subdomain = ext.subdomain or ""
    suffix = (ext.suffix or "").lower()

    url_len = len(raw)
    digits = sum(ch.isdigit() for ch in raw)
    letters = sum(ch.isalpha() for ch in raw)

    lower_url = raw.lower()
    kw_count = sum(1 for kw in SUSPICIOUS_KEYWORDS if kw in lower_url)

    num_subdomains = len([s for s in subdomain.split(".") if s]) if subdomain else 0
    query_params = len(parse_qs(query, keep_blank_values=True)) if query else 0

    return {
        "url_length": float(url_len),
        "domain_length": float(len(host)),
        "num_subdomains": float(num_subdomains),
        "num_dots": float(raw.count(".")),
        "num_hyphens": float(raw.count("-")),
        "num_special_chars": float(len(SPECIAL_CHARS_RE.findall(raw))),
        "has_ip_address": float(_is_ip_host(host)),
        "suspicious_keyword_count": float(kw_count),
        "url_entropy": shannon_entropy(raw),
        "domain_entropy": shannon_entropy(host),
        "path_length": float(len(path)),
        "query_param_count": float(query_params),
        "is_https": float(1 if parsed.scheme.lower() == "https" else 0),
        "is_punycode": float(1 if "xn--" in host else 0),
        "digit_ratio": float(digits / url_len) if url_len else 0.0,
        "letter_ratio": float(letters / url_len) if url_len else 0.0,
        "has_at_symbol": float(1 if "@" in raw else 0),
        "has_double_slash_in_path": float(1 if "//" in path else 0),
        "tld_length": float(len(suffix)),
        "is_suspicious_tld": float(1 if suffix in SUSPICIOUS_TLDS else 0),
    }


def extract_lexical_dataframe(urls: list[str] | pd.Series) -> pd.DataFrame:
    """Batch-extract lexical features into a DataFrame with fixed column ordering."""
    rows = [extract_lexical_features(u) for u in urls]
    return pd.DataFrame(rows, columns=LEXICAL_FEATURE_NAMES, dtype=np.float32)
