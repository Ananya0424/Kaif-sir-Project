from __future__ import annotations

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.learning import award_badge_if_new
from app.core.database import get_db
from app.core.security import AuthActor, assert_child_access, get_current_actor
from app.models.models import (
    Achievement,
    LearningActivity,
    LearningModule,
    LearningProgress,
    LearningSession,
    QuizAttempt,
    VocabularyProgress,
)
from app.schemas.schemas import VocabularyCreateRequest

router = APIRouter(prefix="/api/progress", tags=["Progress & Analytics"])


def _build_period_summary(db: Session, child_id: str, days: int) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    sessions = (
        db.query(LearningSession)
        .filter(LearningSession.child_id == child_id, LearningSession.started_at >= cutoff)
        .all()
    )
    activities = (
        db.query(LearningActivity)
        .filter(LearningActivity.child_id == child_id, LearningActivity.created_at >= cutoff)
        .all()
    )
    quizzes = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.child_id == child_id, QuizAttempt.created_at >= cutoff)
        .all()
    )
    vocab = (
        db.query(VocabularyProgress)
        .filter(VocabularyProgress.child_id == child_id, VocabularyProgress.created_at >= cutoff)
        .all()
    )

    total_minutes = round(sum(s.duration_seconds for s in sessions) / 60.0, 1)
    if total_minutes == 0 and activities:
        total_minutes = round(len(activities) * 2.0, 1)

    lang_counts: dict[str, int] = {}
    for s in sessions:
        lang_counts[s.language] = lang_counts.get(s.language, 0) + 1

    correct_q = sum(1 for q in quizzes if q.is_correct)
    accuracy = round((correct_q / len(quizzes)) * 100, 1) if quizzes else 0.0

    # Daily bucket breakdown
    daily_buckets: dict[str, dict] = {}
    for i in range(days - 1, -1, -1):
        d = (datetime.now(timezone.utc) - timedelta(days=i)).strftime("%Y-%m-%d")
        daily_buckets[d] = {"date": d, "minutes": 0.0, "activities": 0, "quizzes": 0}

    for s in sessions:
        key = s.started_at.strftime("%Y-%m-%d")
        if key in daily_buckets:
            daily_buckets[key]["minutes"] = round(
                daily_buckets[key]["minutes"] + (s.duration_seconds / 60.0), 1
            )
    for a in activities:
        key = a.created_at.strftime("%Y-%m-%d")
        if key in daily_buckets:
            daily_buckets[key]["activities"] += 1
    for q in quizzes:
        key = q.created_at.strftime("%Y-%m-%d")
        if key in daily_buckets:
            daily_buckets[key]["quizzes"] += 1

    return {
        "period_days": days,
        "total_minutes": total_minutes,
        "sessions_count": len(sessions),
        "activities_completed": len(activities),
        "quizzes_attempted": len(quizzes),
        "quizzes_correct": correct_q,
        "quiz_accuracy_percent": accuracy,
        "new_vocabulary_count": len(vocab),
        "language_usage": lang_counts,
        "daily_trend": list(daily_buckets.values()),
        "educational_note": "Tracks learning effort, curiosity, and module participation. Not a medical or psychological assessment.",
    }


@router.get("/{child_id}")
def get_child_progress(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    modules = {m.id: m for m in db.query(LearningModule).all()}
    progress_rows = db.query(LearningProgress).filter(LearningProgress.child_id == child.id).all()
    vocab_count = db.query(VocabularyProgress).filter(VocabularyProgress.child_id == child.id).count()
    badges_count = db.query(Achievement).filter(Achievement.child_id == child.id).count()

    today_summary = _build_period_summary(db, child.id, days=1)

    return {
        "child_id": child.id,
        "child_name": child.name,
        "age": child.age,
        "age_group": child.age_group,
        "stars": child.stars,
        "vocabulary_count": vocab_count,
        "badges_count": badges_count,
        "today_minutes": today_summary["total_minutes"],
        "daily_limit_minutes": child.controls.daily_limit_minutes if child.controls else 30,
        "subjects": [
            {
                "module_id": p.module_id,
                "module_slug": modules[p.module_id].slug if p.module_id in modules else "",
                "module_name": modules[p.module_id].name if p.module_id in modules else "Module",
                "short_title": modules[p.module_id].short_title if p.module_id in modules else "Module",
                "lessons_completed": p.lessons_completed,
                "activities_completed": p.activities_completed,
                "quizzes_taken": p.quizzes_taken,
                "quizzes_correct": p.quizzes_correct,
                "total_minutes": p.total_minutes,
                "mastery_score": p.mastery_score,
                "last_activity_at": p.last_activity_at.isoformat() if p.last_activity_at else None,
            }
            for p in progress_rows
            if p.module_id in modules
        ],
    }


@router.get("/{child_id}/weekly")
def get_weekly_progress(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    return {"child_id": child.id, "child_name": child.name, **_build_period_summary(db, child.id, days=7)}


@router.get("/{child_id}/monthly")
def get_monthly_progress(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    return {"child_id": child.id, "child_name": child.name, **_build_period_summary(db, child.id, days=30)}


@router.get("/{child_id}/vocabulary")
def list_vocabulary(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    words = (
        db.query(VocabularyProgress)
        .filter(VocabularyProgress.child_id == child.id)
        .order_by(VocabularyProgress.last_practiced_at.desc())
        .all()
    )
    return {
        "child_id": child.id,
        "words": [
            {
                "id": w.id,
                "word": w.word,
                "language": w.language,
                "meaning": w.meaning,
                "example_sentence": w.example_sentence,
                "mastery_level": w.mastery_level,
                "practice_count": w.practice_count,
                "last_practiced_at": w.last_practiced_at.isoformat(),
            }
            for w in words
        ],
    }


@router.post("/{child_id}/vocabulary")
def add_or_practice_vocabulary(
    child_id: str,
    payload: VocabularyCreateRequest,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    normalized = payload.word.strip().lower()
    existing = (
        db.query(VocabularyProgress)
        .filter(
            VocabularyProgress.child_id == child.id,
            VocabularyProgress.word == normalized,
            VocabularyProgress.language == payload.language,
        )
        .first()
    )
    if existing:
        existing.practice_count += 1
        existing.mastery_level = min(5, existing.mastery_level + 1)
        existing.last_practiced_at = datetime.now(timezone.utc)
        if payload.example_sentence:
            existing.example_sentence = payload.example_sentence
    else:
        existing = VocabularyProgress(
            child_id=child.id,
            word=normalized,
            language=payload.language,
            meaning=payload.meaning.strip(),
            example_sentence=payload.example_sentence.strip(),
        )
        db.add(existing)

    child.stars += 2
    db.flush()

    total_words = db.query(VocabularyProgress).filter(VocabularyProgress.child_id == child.id).count()
    new_badge = award_badge_if_new(db, child, "vocabulary_master") if total_words >= 5 else None

    db.commit()
    return {
        "word": existing.word,
        "mastery_level": existing.mastery_level,
        "practice_count": existing.practice_count,
        "total_words": total_words,
        "stars_awarded": 2,
        "new_badge": new_badge,
    }
