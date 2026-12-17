"""MongoDB async connection and collection index management."""

from __future__ import annotations

import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings

logger = logging.getLogger("mongodb")

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None


async def connect_to_mongo() -> AsyncIOMotorDatabase:
    global _client, _db
    settings = get_settings()
    _client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
    _db = _client[settings.MONGODB_DB_NAME]

    # Verify connection & create indexes
    await _client.admin.command("ping")
    await _ensure_indexes(_db)
    logger.info("Connected to MongoDB database: %s", settings.MONGODB_DB_NAME)
    return _db


async def close_mongo_connection() -> None:
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None
        logger.info("Closed MongoDB connection.")


def get_database() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("MongoDB is not initialized. Call connect_to_mongo() first.")
    return _db


async def _ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    await db["users"].create_index("username", unique=True)
    await db["users"].create_index("email", unique=True)
    await db["scan_history"].create_index("scan_id", unique=True)
    await db["scan_history"].create_index([("created_at", -1)])
    await db["scan_history"].create_index("user_id")
    await db["scan_history"].create_index("verdict")
    await db["scan_history"].create_index("risk_level")
    await db["threat_intelligence"].create_index("url_hash", unique=True)
    await db["threat_intelligence"].create_index("checked_at")
    await db["model_metadata"].create_index("model_version", unique=True)
    await db["audit_logs"].create_index([("timestamp", -1)])
