from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import ai, auth, children, learning, parent, progress, settings as settings_api
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.rate_limit import SlidingWindowRateLimitMiddleware
from app.models import models  # noqa: F401 - register all 17 tables
from app.services.content.seed_data import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    cfg = get_settings()
    app = FastAPI(
        title="ZAK & AK AI Buddy API",
        description=(
            "Kids AI Buddy ('Think. Speak. Explore. Create. Learn.') — "
            "Multilingual AI Learning, Voicebot, and Child-Safe Intellectual Development Platform."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SlidingWindowRateLimitMiddleware, max_requests_per_minute=cfg.MAX_REQUESTS_PER_MINUTE)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "detail": "Something went wrong on our side. Please try again in a moment.",
                "debug": str(exc) if cfg.DEBUG else None,
            },
        )

    @app.get("/api/health", tags=["Health"])
    def health_check():
        return {
            "status": "ok",
            "app": cfg.APP_NAME,
            "hosting_mode": "vercel_serverless" if cfg.is_vercel else "local",
            "ai_mode": cfg.active_ai_mode,
            "openai_configured": cfg.has_openai_key,
            "database_driver": "postgresql" if "postgres" in cfg.resolved_database_url else "sqlite",
            "ephemeral_db_warning": (
                "Using temporary /tmp SQLite on Vercel. Attach PostgreSQL (Supabase/Neon) via DATABASE_URL for persistent learning history."
                if cfg.is_ephemeral_sqlite
                else None
            ),
            "store_raw_audio": cfg.STORE_RAW_AUDIO,
        }

    app.include_router(auth.router)
    app.include_router(children.router)
    app.include_router(learning.router)
    app.include_router(ai.router)
    app.include_router(progress.router)
    app.include_router(parent.router)
    app.include_router(settings_api.router)

    # Serve compiled React PWA build directly (locally and when Vercel FastAPI preset routes to api/index.py)
    frontend_dist = (Path(__file__).resolve().parents[2] / "frontend" / "dist").resolve()
    if frontend_dist.exists():
        assets_dir = frontend_dist / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str):
            if full_path.startswith("api/"):
                return JSONResponse(status_code=404, content={"detail": "API endpoint not found."})
            if full_path:
                candidate = (frontend_dist / full_path).resolve()
                if candidate.is_relative_to(frontend_dist) and candidate.exists() and candidate.is_file():
                    return FileResponse(str(candidate))
            return FileResponse(str(frontend_dist / "index.html"))

    return app


app = create_app()
