"""Authentication & User Management endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.database.mongodb import get_database
from app.schemas.api_schemas import AuthResponse, UserLoginRequest, UserProfile, UserRegisterRequest
from app.security.auth import create_access_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register_user(payload: UserRegisterRequest, request: Request) -> AuthResponse:
    db = get_database()
    existing = await db["users"].find_one(
        {"$or": [{"username": payload.username.lower()}, {"email": payload.email.lower()}]}
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already registered.",
        )

    user_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()
    # First registered user becomes admin, subsequent users are analysts
    total_users = await db["users"].count_documents({})
    role = "admin" if total_users == 0 else "analyst"

    doc = {
        "user_id": user_id,
        "username": payload.username.lower(),
        "email": payload.email.lower(),
        "full_name": payload.full_name,
        "password_hash": hash_password(payload.password),
        "role": role,
        "created_at": now_iso,
    }
    await db["users"].insert_one(doc)
    await db["audit_logs"].insert_one({
        "action": "user_register",
        "user_id": user_id,
        "username": doc["username"],
        "ip": request.client.host if request.client else "unknown",
        "timestamp": now_iso,
    })

    token = create_access_token(subject=doc["username"], role=role, extra={"user_id": user_id})
    return AuthResponse(
        access_token=token,
        user=UserProfile(
            user_id=user_id,
            username=doc["username"],
            email=doc["email"],
            full_name=doc["full_name"],
            role=role,
            created_at=now_iso,
        ),
    )


@router.post("/login", response_model=AuthResponse)
async def login_user(payload: UserLoginRequest, request: Request) -> AuthResponse:
    db = get_database()
    ident = payload.username_or_email.strip().lower()
    user = await db["users"].find_one({"$or": [{"username": ident}, {"email": ident}]})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    await db["audit_logs"].insert_one({
        "action": "user_login",
        "user_id": user["user_id"],
        "username": user["username"],
        "ip": request.client.host if request.client else "unknown",
        "timestamp": now_iso,
    })

    token = create_access_token(
        subject=user["username"],
        role=user.get("role", "analyst"),
        extra={"user_id": user["user_id"]},
    )
    return AuthResponse(
        access_token=token,
        user=UserProfile(
            user_id=user["user_id"],
            username=user["username"],
            email=user["email"],
            full_name=user.get("full_name"),
            role=user.get("role", "analyst"),
            created_at=user["created_at"],
        ),
    )


@router.get("/me", response_model=UserProfile)
async def get_me(current_user: dict = Depends(get_current_user)) -> UserProfile:
    db = get_database()
    user = await db["users"].find_one({"username": current_user["username"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return UserProfile(**user)
