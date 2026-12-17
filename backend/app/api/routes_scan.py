"""URL Scanning and Scan History endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.core.config import get_settings
from app.database.mongodb import get_database
from app.schemas.api_schemas import ScanHistoryResponse, ScanRequest
from app.security.auth import get_optional_user
from app.security.content_inspector import inspect_website_content_safe
from app.services.risk_engine import compute_risk_assessment
from app.services.threat_intel import lookup_threat_intelligence
from ml.feature_extraction.domain_intel import gather_domain_intelligence

router = APIRouter(prefix="/scan", tags=["Scanning"])


@router.post("")
async def scan_url(
    payload: ScanRequest,
    request: Request,
    current_user: dict | None = Depends(get_optional_user),
) -> dict[str, Any]:
    settings = get_settings()
    db = get_database()
    predictor = request.app.state.predictor

    if not predictor.loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ML models are not loaded yet.",
        )

    url = payload.url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    # 1. Hybrid ML + DL + SHAP/LIME inference
    pred = predictor.predict(url, include_explanations=payload.include_explanations)

    # 2. Domain & Network Intelligence (graceful fallback on unavailable data)
    domain_intel = await gather_domain_intelligence(url, perform_network_lookups=payload.include_domain_intel)

    # 3. Opt-in SSRF-hardened Static HTML Inspection (never executes JS)
    if payload.enable_active_fetch:
        content_analysis = await inspect_website_content_safe(
            url,
            timeout_seconds=settings.FETCH_TIMEOUT_SECONDS,
            max_bytes=settings.FETCH_MAX_BYTES,
            max_redirects=settings.FETCH_MAX_REDIRECTS,
        )
    else:
        content_analysis = {
            "performed": False,
            "status": "opt_in_disabled",
            "content_risk_flags": [],
            "limitations": "Active static HTML fetching is opt-in and was disabled for this scan.",
        }

    # 4. Threat Intelligence Lookup
    if payload.include_threat_intel:
        threat_intel = await lookup_threat_intelligence(url, db=db)
    else:
        threat_intel = {"matches": [], "providers": [], "status": "skipped"}

    # 5. Evidence-Aware Risk Scoring
    risk = compute_risk_assessment(
        hybrid_prob=pred["hybrid_probability"],
        ml_prob=pred["ml_probability"],
        dl_prob=pred["dl_probability"],
        lexical_features=pred["lexical_features"],
        domain_intel=domain_intel,
        content_analysis=content_analysis,
        threat_intel=threat_intel,
    )

    scan_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()
    user_id = current_user.get("user_id") if current_user else "anonymous"

    scan_doc: dict[str, Any] = {
        "scan_id": scan_id,
        "user_id": user_id,
        "url": url,
        "verdict": risk["verdict"],
        "risk_score": risk["risk_score"],
        "risk_level": risk["risk_level"],
        "evidence_breakdown": risk["evidence_breakdown"],
        "lexical_features": pred["lexical_features"],
        "domain_intelligence": domain_intel,
        "content_analysis": content_analysis,
        "threat_intelligence": threat_intel,
        "explanations": pred["explanations"],
        "classical_model_name": pred["classical_model_name"],
        "model_version": settings.ACTIVE_MODEL_VERSION,
        "created_at": now_iso,
    }

    await db["scan_history"].insert_one({**scan_doc})
    await db["audit_logs"].insert_one({
        "action": "url_scan",
        "scan_id": scan_id,
        "user_id": user_id,
        "verdict": risk["verdict"],
        "risk_score": risk["risk_score"],
        "timestamp": now_iso,
    })

    return scan_doc


@router.get("/history", response_model=ScanHistoryResponse)
async def get_scan_history(
    search: Optional[str] = Query(default=None),
    verdict: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ScanHistoryResponse:
    db = get_database()
    query: dict[str, Any] = {}
    if search:
        query["url"] = {"$regex": search, "$options": "i"}
    if verdict:
        query["verdict"] = verdict
    if risk_level:
        query["risk_level"] = risk_level
    if start_date or end_date:
        date_filter: dict[str, str] = {}
        if start_date:
            date_filter["$gte"] = start_date
        if end_date:
            date_filter["$lte"] = end_date
        query["created_at"] = date_filter

    total = await db["scan_history"].count_documents(query)
    skip = (page - 1) * page_size
    cursor = (
        db["scan_history"]
        .find(query, {"_id": 0})
        .sort("created_at", -1)
        .skip(skip)
        .limit(page_size)
    )
    items = await cursor.to_list(length=page_size)
    return ScanHistoryResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{scan_id}")
async def get_scan_detail(scan_id: str) -> dict[str, Any]:
    db = get_database()
    doc = await db["scan_history"].find_one({"scan_id": scan_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    return doc
