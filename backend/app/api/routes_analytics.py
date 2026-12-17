"""Analytics and Model Performance endpoints."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, status

from app.core.config import get_settings
from app.database.mongodb import get_database

router = APIRouter(tags=["Analytics & Models"])


@router.get("/analytics/overview")
async def get_analytics_overview() -> dict[str, Any]:
    db = get_database()
    col = db["scan_history"]

    total_scans = await col.count_documents({})
    phishing_count = await col.count_documents({"verdict": "Phishing"})
    legitimate_count = await col.count_documents({"verdict": "Legitimate"})
    suspicious_count = await col.count_documents({"verdict": "Suspicious"})
    unknown_count = await col.count_documents({"verdict": "Unknown / Insufficient Evidence"})
    high_risk_count = await col.count_documents({"risk_score": {"$gte": 50}})

    # Daily trend aggregation
    pipeline = [
        {
            "$project": {
                "day": {"$substr": ["$created_at", 0, 10]},
                "verdict": 1,
            }
        },
        {
            "$group": {
                "_id": "$day",
                "total": {"$sum": 1},
                "phishing": {"$sum": {"$cond": [{"$eq": ["$verdict", "Phishing"]}, 1, 0]}},
                "legitimate": {"$sum": {"$cond": [{"$eq": ["$verdict", "Legitimate"]}, 1, 0]}},
                "suspicious": {"$sum": {"$cond": [{"$eq": ["$verdict", "Suspicious"]}, 1, 0]}},
            }
        },
        {"$sort": {"_id": 1}},
        {"$limit": 30},
    ]
    trends_raw = await col.aggregate(pipeline).to_list(length=30)
    daily_trends = [
        {
            "date": item["_id"],
            "total": item["total"],
            "phishing": item["phishing"],
            "legitimate": item["legitimate"],
            "suspicious": item["suspicious"],
        }
        for item in trends_raw
    ]

    recent_cursor = col.find(
        {},
        {
            "_id": 0,
            "scan_id": 1,
            "url": 1,
            "verdict": 1,
            "risk_score": 1,
            "risk_level": 1,
            "created_at": 1,
        },
    ).sort("created_at", -1).limit(8)
    recent_scans = await recent_cursor.to_list(length=8)

    return {
        "total_scans": total_scans,
        "phishing_detected": phishing_count,
        "legitimate_urls": legitimate_count,
        "suspicious_urls": suspicious_count,
        "unknown_urls": unknown_count,
        "high_risk_websites": high_risk_count,
        "daily_trends": daily_trends,
        "recent_scans": recent_scans,
    }


@router.get("/models/performance")
async def get_models_performance() -> dict[str, Any]:
    settings = get_settings()
    metrics_dir = Path(settings.RESEARCH_METRICS_DIR)
    eval_path = metrics_dir / "all_models_evaluation.json"
    ds_path = metrics_dir / "dataset_stats.json"

    if not eval_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation metrics not found. Run ML training and evaluation first.",
        )

    eval_data = json.loads(eval_path.read_text(encoding="utf-8"))
    if ds_path.exists():
        eval_data["dataset_stats"] = json.loads(ds_path.read_text(encoding="utf-8"))
    return eval_data
