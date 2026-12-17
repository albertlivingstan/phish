"""Threat Intelligence Lookup endpoint."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.database.mongodb import get_database
from app.schemas.api_schemas import ThreatIntelLookupRequest
from app.services.threat_intel import lookup_threat_intelligence
from ml.feature_extraction.domain_intel import gather_domain_intelligence

router = APIRouter(prefix="/threat-intelligence", tags=["Threat Intelligence"])


@router.post("/lookup")
async def threat_intel_lookup(payload: ThreatIntelLookupRequest) -> dict[str, Any]:
    db = get_database()
    url = payload.url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    ti = await lookup_threat_intelligence(url, db=db)
    domain_intel = await gather_domain_intelligence(url, perform_network_lookups=True)
    return {
        "threat_intelligence": ti,
        "domain_intelligence": domain_intel,
    }
