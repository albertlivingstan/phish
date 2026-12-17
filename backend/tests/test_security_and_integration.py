"""Security, Risk Engine, and API Integration Tests for PhishGuard AI."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app
from app.security.content_inspector import inspect_website_content_safe
from app.services.risk_engine import classify_risk_level, compute_risk_assessment


def test_risk_level_classification() -> None:
    assert classify_risk_level(0) == "Low Risk"
    assert classify_risk_level(24) == "Low Risk"
    assert classify_risk_level(25) == "Moderate Risk"
    assert classify_risk_level(49) == "Moderate Risk"
    assert classify_risk_level(50) == "High Risk"
    assert classify_risk_level(74) == "High Risk"
    assert classify_risk_level(75) == "Critical Risk"
    assert classify_risk_level(100) == "Critical Risk"


def test_risk_engine_phishing_with_ti_match() -> None:
    res = compute_risk_assessment(
        hybrid_prob=0.92,
        ml_prob=0.90,
        dl_prob=0.94,
        lexical_features={"has_ip_address": 1.0, "is_punycode": 0.0, "has_at_symbol": 0.0, "is_https": 0.0, "suspicious_keyword_count": 3.0},
        domain_intel={"dns": {"status": "resolved"}, "ssl": {"ssl_checked": False, "ssl_valid": False}, "whois": {"whois_available": False}},
        content_analysis={"performed": False, "content_risk_flags": []},
        threat_intel={"matches": ["OpenPhish"]},
    )
    assert res["verdict"] == "Phishing"
    assert res["risk_score"] >= 75
    assert res["risk_level"] == "Critical Risk"
    assert res["evidence_breakdown"]["threat_intel_matches_count"] == 1


def test_risk_engine_missing_whois_not_penalized() -> None:
    res = compute_risk_assessment(
        hybrid_prob=0.05,
        ml_prob=0.04,
        dl_prob=0.06,
        lexical_features={"has_ip_address": 0.0, "is_punycode": 0.0, "has_at_symbol": 0.0, "is_https": 1.0, "suspicious_keyword_count": 0.0},
        domain_intel={"dns": {"status": "resolved"}, "ssl": {"ssl_checked": True, "ssl_valid": True}, "whois": {"whois_available": False}},
        content_analysis={"performed": False, "content_risk_flags": []},
        threat_intel={"matches": []},
    )
    assert res["verdict"] == "Legitimate"
    assert res["risk_score"] <= 24
    assert res["risk_level"] == "Low Risk"


def test_risk_engine_insufficient_evidence_state() -> None:
    res = compute_risk_assessment(
        hybrid_prob=0.50,
        ml_prob=0.52,
        dl_prob=0.48,
        lexical_features={"has_ip_address": 0.0, "is_punycode": 0.0, "has_at_symbol": 0.0, "is_https": 1.0, "suspicious_keyword_count": 0.0},
        domain_intel={"dns": {"status": "unavailable"}, "ssl": {"ssl_checked": False, "ssl_valid": False}, "whois": {"whois_available": False}},
        content_analysis={"performed": False, "content_risk_flags": []},
        threat_intel={"matches": []},
    )
    assert res["verdict"] == "Unknown / Insufficient Evidence"


@pytest.mark.asyncio
async def test_content_inspector_blocks_ssrf_targets() -> None:
    for target in [
        "http://127.0.0.1:8000/api/health",
        "http://169.254.169.254/latest/meta-data/",
        "http://localhost/admin",
    ]:
        res = await inspect_website_content_safe(target)
        assert res["performed"] is False
        assert res["status"] == "blocked_ssrf"
        assert "ssrf_blocked_target" in res["content_risk_flags"]


def test_api_health_endpoint() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert "model_version" in body
