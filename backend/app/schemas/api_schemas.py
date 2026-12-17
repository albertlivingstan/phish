"""Pydantic schemas for PhishGuard AI REST API."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, EmailStr, Field


class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_-]+$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: Optional[str] = Field(default=None, max_length=100)


class UserLoginRequest(BaseModel):
    username_or_email: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=1, max_length=128)


class UserProfile(BaseModel):
    user_id: str
    username: str
    email: str
    full_name: Optional[str] = None
    role: str
    created_at: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile


class ScanRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=2048)
    enable_active_fetch: bool = Field(
        default=False,
        description="Opt-in SSRF-hardened static HTML inspection (never executes JS).",
    )
    include_explanations: bool = True
    include_threat_intel: bool = True
    include_domain_intel: bool = True


class ThreatIntelLookupRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=2048)


class ScanSummaryItem(BaseModel):
    scan_id: str
    url: str
    verdict: str
    risk_score: int
    risk_level: str
    hybrid_probability: float
    model_version: str
    created_at: str


class ScanHistoryResponse(BaseModel):
    items: list[dict[str, Any]]
    total: int
    page: int
    page_size: int
