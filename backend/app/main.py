"""PhishGuard AI — FastAPI Application Entrypoint."""

from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

# Ensure project root is importable for `ml.*` modules
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.api.routes_analytics import router as analytics_router
from app.api.routes_auth import router as auth_router
from app.api.routes_reports import router as reports_router
from app.api.routes_scan import router as scan_router
from app.api.routes_threat_intel import router as threat_intel_router
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.database.mongodb import close_mongo_connection, connect_to_mongo, get_database_mode
from app.models.hybrid_predictor import HybridPredictorService

logger = logging.getLogger("phishguard.main")
limiter = Limiter(key_func=get_remote_address, default_limits=["100/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.LOG_LEVEL)

    # Connect to MongoDB
    try:
        await connect_to_mongo()
    except Exception as exc:
        logger.warning("MongoDB connection failed at startup: %s", exc)

    # Load ML + DL + Fusion + SHAP/LIME models
    predictor = HybridPredictorService(Path(settings.ML_MODELS_DIR))
    try:
        predictor.load()
    except Exception as exc:
        logger.warning("Failed to load ML models at startup: %s", exc)
    app.state.predictor = predictor

    yield

    await close_mongo_connection()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="Explainable Hybrid Intelligence Framework for Real-Time Phishing Website Detection",
        lifespan=lifespan,
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get(f"{settings.API_V1_PREFIX}/health", tags=["Health"])
    async def health_check(request: Request) -> JSONResponse:
        predictor: HybridPredictorService = request.app.state.predictor
        return JSONResponse({
            "status": "ok",
            "app": settings.APP_NAME,
            "database_mode": get_database_mode(),
            "models_loaded": predictor.loaded,
            "classical_model": predictor.best_ml_name if predictor.loaded else None,
            "model_version": settings.ACTIVE_MODEL_VERSION,
        })

    app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
    app.include_router(scan_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analytics_router, prefix=settings.API_V1_PREFIX)
    app.include_router(threat_intel_router, prefix=settings.API_V1_PREFIX)
    app.include_router(reports_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
