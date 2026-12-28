"""MongoDB async connection with automatic in-memory fallback when MongoDB is unavailable."""

from __future__ import annotations

import logging
import re
from typing import Any, Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings

logger = logging.getLogger("mongodb")

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[Any] = None
_db_mode: str = "uninitialized"


class _InMemoryCursor:
    def __init__(self, docs: list[dict[str, Any]], projection: dict[str, int] | None = None) -> None:
        self._docs = docs
        self._projection = projection

    def sort(self, field: str, direction: int = 1) -> "_InMemoryCursor":
        reverse = direction == -1
        self._docs.sort(key=lambda d: str(d.get(field, "")), reverse=reverse)
        return self

    def skip(self, n: int) -> "_InMemoryCursor":
        self._docs = self._docs[n:]
        return self

    def limit(self, n: int) -> "_InMemoryCursor":
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        res = self._docs[:length] if length is not None else self._docs
        if self._projection:
            include = {k for k, v in self._projection.items() if v == 1}
            exclude = {k for k, v in self._projection.items() if v == 0}
            filtered = []
            for d in res:
                if include:
                    filtered.append({k: d[k] for k in include if k in d})
                else:
                    filtered.append({k: v for k, v in d.items() if k not in exclude})
            return filtered
        return [dict(d) for d in res]


class _InMemoryAggregateCursor:
    def __init__(self, docs: list[dict[str, Any]]) -> None:
        self._docs = docs

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        return self._docs[:length] if length is not None else self._docs


def _matches(doc: dict[str, Any], query: dict[str, Any]) -> bool:
    for k, v in query.items():
        if k == "$or":
            if not any(_matches(doc, sub) for sub in v):
                return False
            continue
        val = doc.get(k)
        if isinstance(v, dict):
            if "$regex" in v:
                flags = re.IGNORECASE if "i" in v.get("$options", "") else 0
                if not re.search(v["$regex"], str(val or ""), flags):
                    return False
            if "$gte" in v and (val is None or val < v["$gte"]):
                return False
            if "$lte" in v and (val is None or val > v["$lte"]):
                return False
        else:
            if val != v:
                return False
    return True


class _InMemoryCollection:
    def __init__(self) -> None:
        self._rows: list[dict[str, Any]] = []

    async def create_index(self, *args: Any, **kwargs: Any) -> None:
        return None

    async def find_one(self, query: dict[str, Any], projection: dict[str, int] | None = None) -> dict[str, Any] | None:
        for d in self._rows:
            if _matches(d, query):
                res = dict(d)
                if projection:
                    exclude = {k for k, v in projection.items() if v == 0}
                    for ex in exclude:
                        res.pop(ex, None)
                return res
        return None

    async def insert_one(self, doc: dict[str, Any]) -> None:
        self._rows.append(dict(doc))

    async def update_one(self, query: dict[str, Any], update: dict[str, Any], upsert: bool = False) -> None:
        for idx, d in enumerate(self._rows):
            if _matches(d, query):
                if "$set" in update:
                    self._rows[idx].update(update["$set"])
                return
        if upsert:
            new_doc = dict(query)
            if "$set" in update:
                new_doc.update(update["$set"])
            self._rows.append(new_doc)

    async def count_documents(self, query: dict[str, Any]) -> int:
        if not query:
            return len(self._rows)
        return sum(1 for d in self._rows if _matches(d, query))

    def find(self, query: dict[str, Any], projection: dict[str, int] | None = None) -> _InMemoryCursor:
        matched = [dict(d) for d in self._rows if _matches(d, query)]
        return _InMemoryCursor(matched, projection)

    def aggregate(self, pipeline: list[dict[str, Any]]) -> _InMemoryAggregateCursor:
        # Supports the daily trend aggregation used by /api/analytics/overview
        by_day: dict[str, dict[str, Any]] = {}
        for d in self._rows:
            day = str(d.get("created_at", ""))[:10]
            if not day:
                continue
            bucket = by_day.setdefault(
                day, {"_id": day, "total": 0, "phishing": 0, "legitimate": 0, "suspicious": 0}
            )
            bucket["total"] += 1
            verdict = d.get("verdict")
            if verdict == "Phishing":
                bucket["phishing"] += 1
            elif verdict == "Legitimate":
                bucket["legitimate"] += 1
            elif verdict == "Suspicious":
                bucket["suspicious"] += 1
        out = sorted(by_day.values(), key=lambda x: x["_id"])[-30:]
        return _InMemoryAggregateCursor(out)


class InMemoryDatabase:
    """In-memory fallback database preserving Motor collection semantics."""

    def __init__(self) -> None:
        self._collections: dict[str, _InMemoryCollection] = {}

    def __getitem__(self, name: str) -> _InMemoryCollection:
        if name not in self._collections:
            self._collections[name] = _InMemoryCollection()
        return self._collections[name]


async def connect_to_mongo() -> Any:
    global _client, _db, _db_mode
    settings = get_settings()
    try:
        _client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=3000)
        _db = _client[settings.MONGODB_DB_NAME]
        await _client.admin.command("ping")
        await _ensure_indexes(_db)
        _db_mode = "mongodb"
        logger.info("Connected to MongoDB database: %s", settings.MONGODB_DB_NAME)
        return _db
    except Exception as exc:
        logger.warning("MongoDB unreachable (%s). Using InMemoryDatabase fallback.", exc)
        _client = None
        _db = InMemoryDatabase()
        _db_mode = "in_memory_fallback"
        return _db


async def close_mongo_connection() -> None:
    global _client, _db, _db_mode
    if _client is not None:
        _client.close()
    _client = None
    _db = None
    _db_mode = "uninitialized"


def get_database() -> Any:
    global _db, _db_mode
    if _db is None:
        _db = InMemoryDatabase()
        _db_mode = "in_memory_fallback"
    return _db


def get_database_mode() -> str:
    return _db_mode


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
