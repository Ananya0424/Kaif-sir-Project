from __future__ import annotations

import sys
from pathlib import Path

# Make backend/app importable in Vercel's Python Serverless runtime
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.content.seed_data import seed_database  # noqa: E402

# Ensure tables and initial curriculum/profiles exist even on cold serverless starts
Base.metadata.create_all(bind=engine)
_db = SessionLocal()
try:
    seed_database(_db)
finally:
    _db.close()

__all__ = ["app"]
