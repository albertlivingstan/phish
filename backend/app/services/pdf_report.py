"""PDF security report generator using ReportLab."""

from __future__ import annotations

import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_scan_pdf(scan: dict[str, Any]) -> bytes:
    """Generate a structured cybersecurity scan report PDF."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f"PhishGuard Report {scan.get('scan_id')}")
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "PGTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "PGH2",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=12,
        spaceAfter=6,
    )
    normal = styles["BodyText"]

    story = [
        Paragraph("PhishGuard AI — Cyber Threat Analysis Report", title_style),
        Paragraph(f"<b>Scan ID:</b> {scan.get('scan_id')}", normal),
        Paragraph(f"<b>Target URL:</b> {scan.get('url')}", normal),
        Paragraph(f"<b>Timestamp (UTC):</b> {scan.get('created_at')}", normal),
        Paragraph(f"<b>Model Version:</b> {scan.get('model_version')}", normal),
        Spacer(1, 12),
    ]

    # Verdict Summary Table
    verdict = scan.get("verdict", "Unknown")
    risk_score = scan.get("risk_score", 0)
    risk_level = scan.get("risk_level", "Unknown")
    eb = scan.get("evidence_breakdown", {})

    summary_data = [
        ["Metric", "Value"],
        ["Final Verdict", str(verdict)],
        ["Normalized Risk Score", f"{risk_score} / 100 ({risk_level})"],
        ["Hybrid Fusion Probability", f"{eb.get('hybrid_probability', 0):.4f}"],
        ["Classical ML Probability", f"{eb.get('ml_probability', 0):.4f}"],
        ["CharCNN-BiLSTM Probability", f"{eb.get('dl_probability', 0):.4f}"],
        ["Threat Intel Matches", str(eb.get("threat_intel_matches_count", 0))],
    ]
    tbl = Table(summary_data, colWidths=[210, 290])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)

    # Rule-based indicators
    story.append(Paragraph("Rule-Based & Content Indicators", h2_style))
    rules = eb.get("rule_indicators") or []
    if rules:
        for r in rules:
            story.append(Paragraph(f"• {r}", normal))
    else:
        story.append(Paragraph("No deterministic rule-based red flags triggered.", normal))

    # Explainable AI (SHAP)
    explanations = scan.get("explanations") or {}
    shap_top = (explanations.get("shap") or {}).get("top_features") or []
    if shap_top:
        story.append(Paragraph("Top SHAP Feature Attributions", h2_style))
        shap_rows = [["Feature", "Value", "SHAP Impact", "Signal"]]
        for item in shap_top[:8]:
            shap_rows.append([
                str(item.get("feature")),
                str(item.get("value")),
                f"{item.get('shap_value', 0):+.4f}",
                str(item.get("direction")),
            ])
        stbl = Table(shap_rows, colWidths=[160, 80, 100, 160])
        stbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(stbl)

    # Limitations
    lims = explanations.get("limitations") or [
        "Predictions are probabilistic and subject to domain/temporal drift."
    ]
    story.append(Paragraph("Confidence & Analytical Limitations", h2_style))
    for lim in lims:
        story.append(Paragraph(f"• {lim}", normal))

    doc.build(story)
    return buf.getvalue()
