"""Evidence-aware risk scoring engine (0-100) for PhishGuard AI.

Separates ML/DL statistical probability, external Threat Intelligence matches,
and deterministic rule-based / static HTML indicators.
"""

from __future__ import annotations

from typing import Any


def classify_risk_level(score: int) -> str:
    if score <= 24:
        return "Low Risk"
    if score <= 49:
        return "Moderate Risk"
    if score <= 74:
        return "High Risk"
    return "Critical Risk"


def compute_risk_assessment(
    hybrid_prob: float,
    ml_prob: float,
    dl_prob: float,
    lexical_features: dict[str, float],
    domain_intel: dict[str, Any],
    content_analysis: dict[str, Any],
    threat_intel: dict[str, Any],
) -> dict[str, Any]:
    """Compute calibrated 0-100 risk score, verdict, and evidence breakdown."""
    # 1. ML / Hybrid component (0..70 base weight, or up to 85 if no TI match)
    ml_score = round(float(hybrid_prob) * 70.0, 2)

    # 2. Rule-based indicators (0..20)
    rule_flags: list[str] = []
    rule_points = 0.0

    if lexical_features.get("has_ip_address", 0) == 1.0:
        rule_points += 6.0
        rule_flags.append("Raw IP address used in hostname")
    if lexical_features.get("is_punycode", 0) == 1.0:
        rule_points += 5.0
        rule_flags.append("Internationalized punycode (xn--) domain")
    if lexical_features.get("has_at_symbol", 0) == 1.0:
        rule_points += 4.0
        rule_flags.append("'@' symbol present in URL")
    if lexical_features.get("is_https", 0) == 0.0:
        rule_points += 3.0
        rule_flags.append("Unencrypted HTTP scheme")
    if lexical_features.get("suspicious_keyword_count", 0) >= 2:
        rule_points += 3.0
        rule_flags.append("Multiple phishing-associated keywords in URL")

    ssl_info = domain_intel.get("ssl", {})
    if ssl_info.get("ssl_checked") and not ssl_info.get("ssl_valid"):
        rule_points += 6.0
        rule_flags.append(f"Invalid TLS certificate ({ssl_info.get('status')})")

    whois_info = domain_intel.get("whois", {})
    age_days = whois_info.get("domain_age_days")
    if whois_info.get("whois_available") and age_days is not None and age_days < 30:
        rule_points += 5.0
        rule_flags.append(f"Newly registered domain ({age_days} days old)")

    content_flags = content_analysis.get("content_risk_flags", [])
    for flag in content_flags:
        if flag == "external_form_submission_target":
            rule_points += 6.0
            rule_flags.append("HTML form submits to external domain")
        elif flag == "hidden_iframe_detected":
            rule_points += 5.0
            rule_flags.append("Hidden iframe detected in static HTML")
        elif flag == "redirect_domain_mismatch":
            rule_points += 4.0
            rule_flags.append("HTTP redirect changes destination domain")
        elif flag == "multiple_suspicious_js_patterns":
            rule_points += 4.0
            rule_flags.append("Multiple obfuscated/suspicious JS patterns")

    rule_score = min(20.0, rule_points)

    # 3. Threat Intelligence component (0..35 boost on confirmed match)
    ti_matches = threat_intel.get("matches", [])
    ti_score = 35.0 if len(ti_matches) > 0 else 0.0

    # Combine & clamp 0..100
    raw_total = ml_score + rule_score + ti_score
    # If neither TI nor rule flags exist and hybrid_prob is high, scale ML contribution cleanly
    if ti_score == 0 and rule_score == 0:
        raw_total = float(hybrid_prob) * 85.0

    risk_score = int(max(0, min(100, round(raw_total))))
    risk_level = classify_risk_level(risk_score)

    # 4. Determine Verdict including Insufficient Evidence check
    dns_status = domain_intel.get("dns", {}).get("status", "skipped")
    whois_avail = whois_info.get("whois_available", False)
    ssl_checked = ssl_info.get("ssl_checked", False)
    model_uncertain = 0.38 <= hybrid_prob <= 0.62

    if len(ti_matches) > 0 or risk_score >= 65:
        verdict = "Phishing"
    elif risk_score >= 35:
        if model_uncertain and dns_status in ("unavailable", "timeout", "unresolved") and not whois_avail and not ssl_checked:
            verdict = "Unknown / Insufficient Evidence"
        else:
            verdict = "Suspicious"
    else:
        if model_uncertain and dns_status in ("unavailable", "timeout") and not content_analysis.get("performed"):
            verdict = "Unknown / Insufficient Evidence"
        else:
            verdict = "Legitimate"

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "verdict": verdict,
        "evidence_breakdown": {
            "ml_probability": round(float(ml_prob), 4),
            "dl_probability": round(float(dl_prob), 4),
            "hybrid_probability": round(float(hybrid_prob), 4),
            "ml_contribution_points": round(ml_score, 2),
            "rule_contribution_points": round(rule_score, 2),
            "threat_intel_contribution_points": round(ti_score, 2),
            "rule_indicators": rule_flags,
            "threat_intel_matches_count": len(ti_matches),
        },
    }
