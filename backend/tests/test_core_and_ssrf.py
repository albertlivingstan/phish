"""Unit tests for lexical features, SSRF guard, and JWT auth."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.security.auth import create_access_token, decode_access_token, hash_password, verify_password
from app.security.ssrf_guard import SSRFBlockedError, is_ip_allowed, validate_url_and_resolve
from ml.feature_extraction.lexical import LEXICAL_FEATURE_NAMES, extract_lexical_features


def test_lexical_features_completeness() -> None:
    feats = extract_lexical_features("https://www.google.com/search?q=phishguard")
    assert set(feats.keys()) == set(LEXICAL_FEATURE_NAMES)
    assert feats["is_https"] == 1.0
    assert feats["has_ip_address"] == 0.0
    assert feats["is_punycode"] == 0.0
    assert feats["query_param_count"] == 1.0


def test_lexical_features_suspicious_patterns() -> None:
    url = "http://192.168.1.10/login/verify-account/paypal?user=1&token=2"
    feats = extract_lexical_features(url)
    assert feats["is_https"] == 0.0
    assert feats["has_ip_address"] == 1.0
    assert feats["suspicious_keyword_count"] >= 3.0
    assert feats["query_param_count"] == 2.0

    puny = extract_lexical_features("https://xn--pple-43d.com/signin")
    assert puny["is_punycode"] == 1.0


@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://127.0.0.1/admin",
        "http://localhost:8000/api",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://10.0.0.1/internal",
        "http://192.168.1.1/router",
        "http://172.16.5.4/secret",
        "http://service.local/health",
        "file:///etc/passwd",
        "ftp://example.com/file",
    ],
)
def test_ssrf_guard_blocks_internal_targets(blocked_url: str) -> None:
    with pytest.raises(SSRFBlockedError):
        validate_url_and_resolve(blocked_url)


def test_is_ip_allowed() -> None:
    assert is_ip_allowed("8.8.8.8") is True
    assert is_ip_allowed("1.1.1.1") is True
    assert is_ip_allowed("127.0.0.1") is False
    assert is_ip_allowed("169.254.169.254") is False
    assert is_ip_allowed("10.20.30.40") is False
    assert is_ip_allowed("::1") is False


def test_password_and_jwt_roundtrip() -> None:
    hashed = hash_password("StrongPass!234")
    assert verify_password("StrongPass!234", hashed) is True
    assert verify_password("WrongPass", hashed) is False

    token = create_access_token(subject="analyst1", role="analyst", extra={"user_id": "u123"})
    decoded = decode_access_token(token)
    assert decoded["sub"] == "analyst1"
    assert decoded["role"] == "analyst"
    assert decoded["user_id"] == "u123"
