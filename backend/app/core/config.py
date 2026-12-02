from __future__ import annotations

import os
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "ZAK & AK AI Buddy"
    APP_ENV: str = "development"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:8000,http://127.0.0.1:5173,http://127.0.0.1:8000"

    # Security
    JWT_SECRET_KEY: str = "dev-only-change-me-zak-ak-ai-buddy-secret-key-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    CHILD_SESSION_EXPIRE_MINUTES: int = 180

    # Database (PostgreSQL in production / Supabase, SQLite zero-config default locally)
    DATABASE_URL: str = "sqlite:///./zak_ak_buddy.db"

    # AI Provider
    AI_PROVIDER: str = "auto"  # auto | openai | mock
    OPENAI_API_KEY: str = ""
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_MODERATION_MODEL: str = "omni-moderation-latest"

    # Voice Providers (Modular & Provider-Independent)
    STT_PROVIDER: str = "auto"  # auto | openai_whisper | mock
    TTS_PROVIDER: str = "auto"  # auto | openai_tts | browser_webspeech | mock
    LANG_DETECT_PROVIDER: str = "heuristic"  # heuristic | openai
    OPENAI_STT_MODEL: str = "whisper-1"
    OPENAI_TTS_MODEL: str = "tts-1"
    OPENAI_TTS_VOICE_EN_IN: str = "nova"
    OPENAI_TTS_VOICE_HI: str = "shimmer"
    OPENAI_TTS_VOICE_REGIONAL: str = "alloy"

    # Child Safety & Privacy
    STORE_RAW_AUDIO: bool = False
    DEFAULT_RETENTION_DAYS: int = 30
    MAX_REQUESTS_PER_MINUTE: int = 120
    DEFAULT_REGIONAL_LANGUAGE: str = "pa"

    # Demo Seed Data
    SEED_DEMO_DATA: bool = True
    DEMO_PARENT_EMAIL: str = "parent@zakakbuddy.local"
    DEMO_PARENT_PASSWORD: str = "ParentPass@2026"
    DEMO_PARENT_PIN: str = "2468"

    @property
    def is_vercel(self) -> bool:
        return os.getenv("VERCEL") == "1" or bool(os.getenv("VERCEL_ENV"))

    @property
    def resolved_database_url(self) -> str:
        # Support Vercel Postgres / Neon / Supabase POSTGRES_URL automatically
        raw_url = (self.DATABASE_URL or "").strip()
        env_pg = (os.getenv("POSTGRES_URL") or os.getenv("POSTGRES_PRISMA_URL") or "").strip()
        if raw_url == "sqlite:///./zak_ak_buddy.db" and env_pg:
            raw_url = env_pg

        if raw_url.startswith("postgres://"):
            return "postgresql+psycopg2://" + raw_url[len("postgres://") :]
        if raw_url.startswith("postgresql://"):
            return "postgresql+psycopg2://" + raw_url[len("postgresql://") :]

        # Vercel Lambda filesystem (/var/task) is read-only; use writable /tmp for demo fallback
        if self.is_vercel and raw_url == "sqlite:///./zak_ak_buddy.db":
            return "sqlite:////tmp/zak_ak_buddy.db"

        return raw_url

    @property
    def is_ephemeral_sqlite(self) -> bool:
        return self.is_vercel and self.resolved_database_url.startswith("sqlite")

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        vercel_url = (os.getenv("VERCEL_URL") or "").strip()
        if vercel_url:
            origins.append(f"https://{vercel_url}")
        vercel_prod = (os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or "").strip()
        if vercel_prod:
            origins.append(f"https://{vercel_prod}")
        return list(dict.fromkeys(origins))

    @property
    def has_openai_key(self) -> bool:
        key = (self.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY", "")).strip()
        return bool(key and not key.startswith("sk-your-") and len(key) > 15)

    @property
    def active_ai_mode(self) -> str:
        if self.AI_PROVIDER == "mock":
            return "mock"
        if self.AI_PROVIDER == "openai" and self.has_openai_key:
            return "openai"
        if self.AI_PROVIDER == "auto" and self.has_openai_key:
            return "openai"
        return "mock"


@lru_cache
def get_settings() -> Settings:
    return Settings()
