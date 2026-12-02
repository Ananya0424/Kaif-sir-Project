from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import AuthActor, assert_child_access, get_current_actor
from app.models.models import (
    Achievement,
    Child,
    LearningActivity,
    LearningModule,
    LearningProgress,
    LearningSession,
    Lesson,
    QuizAttempt,
    QuizQuestion,
)
from app.schemas.schemas import (
    ActivityLogRequest,
    LearningCompleteRequest,
    LearningStartRequest,
    OfflineSyncRequest,
    QuizSubmitRequest,
)
from app.services.content.seed_data import BADGE_CATALOG

router = APIRouter(tags=["Learning & Curriculum"])


def award_badge_if_new(db: Session, child: Child, badge_code: str) -> Optional[dict]:
    meta = BADGE_CATALOG.get(badge_code)
    if not meta:
        return None
    exists = (
        db.query(Achievement)
        .filter(Achievement.child_id == child.id, Achievement.badge_code == badge_code)
        .first()
    )
    if exists:
        return None
    ach = Achievement(
        child_id=child.id,
        badge_code=badge_code,
        title=meta["title"],
        description=meta["description"],
        icon=meta["icon"],
        stars_awarded=meta["stars"],
    )
    child.stars += meta["stars"]
    db.add(ach)
    return {
        "badge_code": badge_code,
        "title": meta["title"],
        "description": meta["description"],
        "icon": meta["icon"],
        "stars_awarded": meta["stars"],
    }


def _get_or_create_progress(db: Session, child_id: str, module_id: str) -> LearningProgress:
    prog = (
        db.query(LearningProgress)
        .filter(LearningProgress.child_id == child_id, LearningProgress.module_id == module_id)
        .first()
    )
    if not prog:
        prog = LearningProgress(child_id=child_id, module_id=module_id)
        db.add(prog)
        db.flush()
    return prog


@router.get("/api/modules")
def list_modules(
    child_id: Optional[str] = Query(default=None),
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    enabled_set = None
    if child_id:
        child = assert_child_access(actor, child_id, db)
        if child.controls and child.controls.enabled_modules_json:
            enabled_set = set(child.controls.enabled_modules_json)

    modules = db.query(LearningModule).order_by(LearningModule.display_order.asc()).all()
    return {
        "modules": [
            {
                "id": m.id,
                "slug": m.slug,
                "name": m.name,
                "short_title": m.short_title,
                "description": m.description,
                "icon": m.icon,
                "color_theme": m.color_theme,
                "display_order": m.display_order,
                "enabled": (m.slug in enabled_set) if enabled_set is not None else True,
            }
            for m in modules
        ]
    }


@router.get("/api/modules/{module_id}")
def get_module(
    module_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    mod = (
        db.query(LearningModule)
        .filter((LearningModule.id == module_id) | (LearningModule.slug == module_id))
        .first()
    )
    if not mod:
        raise HTTPException(status_code=404, detail="Learning module not found.")
    lessons = db.query(Lesson).filter(Lesson.module_id == mod.id).all()
    return {
        "id": mod.id,
        "slug": mod.slug,
        "name": mod.name,
        "short_title": mod.short_title,
        "description": mod.description,
        "icon": mod.icon,
        "color_theme": mod.color_theme,
        "lessons_count": len(lessons),
    }


@router.get("/api/lessons")
def list_lessons(
    module_slug: Optional[str] = Query(default=None),
    age_group: Optional[str] = Query(default=None),
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    q = db.query(Lesson)
    if module_slug:
        mod = db.query(LearningModule).filter(LearningModule.slug == module_slug).first()
        if not mod:
            return {"lessons": []}
        q = q.filter(Lesson.module_id == mod.id)
    if age_group:
        q = q.filter(Lesson.age_group.in_([age_group, "all"]))
    lessons = q.order_by(Lesson.difficulty.asc()).all()
    return {
        "lessons": [
            {
                "id": l.id,
                "module_id": l.module_id,
                "age_group": l.age_group,
                "title": l.title,
                "summary": l.summary,
                "language": l.language,
                "content": l.content_json,
                "difficulty": l.difficulty,
                "estimated_minutes": l.estimated_minutes,
                "is_offline_cached": l.is_offline_cached,
            }
            for l in lessons
        ]
    }


@router.get("/api/quizzes/{child_id}")
def get_quizzes_for_child(
    child_id: str,
    module_slug: str = Query(default="general-knowledge-world"),
    limit: int = Query(default=5, ge=1, le=15),
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    mod = db.query(LearningModule).filter(LearningModule.slug == module_slug).first()
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found.")

    questions = (
        db.query(QuizQuestion)
        .filter(
            QuizQuestion.module_id == mod.id,
            QuizQuestion.age_group.in_([child.age_group, "all"]),
        )
        .order_by(QuizQuestion.difficulty.asc())
        .limit(limit)
        .all()
    )
    return {
        "child_id": child.id,
        "module_slug": module_slug,
        "age_group": child.age_group,
        "questions": [
            {
                "id": q.id,
                "category": q.category,
                "question_text": q.question_text,
                "options": q.options_json,
                "hint_text": q.hint_text,
                "difficulty": q.difficulty,
            }
            for q in questions
        ],
    }


@router.post("/api/quizzes/submit")
def submit_quiz_answer(
    payload: QuizSubmitRequest,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, payload.child_id, db)
    question = db.query(QuizQuestion).filter(QuizQuestion.id == payload.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Quiz question not found.")

    is_correct = payload.selected_answer.strip().lower() == question.correct_answer.strip().lower()
    attempt = QuizAttempt(
        child_id=child.id,
        question_id=question.id,
        module_id=question.module_id,
        selected_answer=payload.selected_answer,
        is_correct=is_correct,
        hints_used=payload.hints_used,
        time_taken_seconds=payload.time_taken_seconds,
    )
    db.add(attempt)

    # Reward effort even when trying hard!
    effort_stars = 3 if is_correct else 1
    child.stars += effort_stars

    prog = _get_or_create_progress(db, child.id, question.module_id)
    prog.quizzes_taken += 1
    if is_correct:
        prog.quizzes_correct += 1
    prog.last_activity_at = datetime.now(timezone.utc)
    accuracy = (prog.quizzes_correct / max(1, prog.quizzes_taken)) * 100
    prog.mastery_score = round(min(100.0, (prog.mastery_score * 0.5) + (accuracy * 0.5)), 1)

    # Adaptive difficulty adjustment
    if child.settings:
        if is_correct and payload.hints_used == 0 and child.settings.difficulty_level < 5:
            child.settings.difficulty_level = min(5, child.settings.difficulty_level + 1)
        elif not is_correct and child.settings.difficulty_level > 1:
            child.settings.difficulty_level = max(1, child.settings.difficulty_level - 1)

    mod = db.query(LearningModule).filter(LearningModule.id == question.module_id).first()
    new_badge = None
    if mod:
        if mod.slug == "brain-maths-academy" and prog.quizzes_taken >= 2:
            new_badge = award_badge_if_new(db, child, "maths_star")
        elif mod.slug == "general-knowledge-world" and prog.quizzes_taken >= 2:
            new_badge = award_badge_if_new(db, child, "gk_explorer")
        elif mod.slug == "science-explorer":
            new_badge = award_badge_if_new(db, child, "curious_scientist")

    db.commit()

    encouragement = (
        f"Brilliant work, {child.name}! You got it right! {question.explanation_text}"
        if is_correct
        else f"Awesome effort, {child.name}! Learning happens when we try. Hint: {question.hint_text}"
    )
    return {
        "is_correct": is_correct,
        "correct_answer": question.correct_answer if is_correct or payload.hints_used >= 1 else None,
        "hint_text": question.hint_text,
        "explanation_text": question.explanation_text if is_correct else None,
        "encouragement": encouragement,
        "stars_awarded": effort_stars,
        "total_stars": child.stars,
        "new_badge": new_badge,
    }


@router.post("/api/learning/start")
def start_learning_session(
    payload: LearningStartRequest,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, payload.child_id, db)
    if child.controls and child.controls.is_paused:
        raise HTTPException(
            status_code=403,
            detail=child.controls.pause_reason or "Learning time is paused by your parent.",
        )

    mod = db.query(LearningModule).filter(LearningModule.slug == payload.module_slug).first()
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found.")

    if child.controls and child.controls.enabled_modules_json:
        if payload.module_slug not in child.controls.enabled_modules_json:
            raise HTTPException(
                status_code=403,
                detail="This learning module is currently turned off in Parent Controls.",
            )

    session = LearningSession(
        child_id=child.id,
        module_id=mod.id,
        device_id=payload.device_id,
        language=payload.language,
        status="active",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "session_id": session.id,
        "child_id": child.id,
        "module_slug": mod.slug,
        "suggested_session_minutes": child.controls.suggested_session_minutes if child.controls else 10,
        "daily_limit_minutes": child.controls.daily_limit_minutes if child.controls else 30,
        "started_at": session.started_at.isoformat(),
    }


@router.post("/api/learning/complete")
def complete_learning_session(
    payload: LearningCompleteRequest,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    session = db.query(LearningSession).filter(LearningSession.id == payload.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Learning session not found.")

    child = assert_child_access(actor, session.child_id, db)
    session.ended_at = datetime.now(timezone.utc)
    session.duration_seconds = payload.duration_seconds
    session.status = "completed"
    session.summary_note = payload.summary_note

    child.stars += payload.stars_earned
    if session.module_id:
        prog = _get_or_create_progress(db, child.id, session.module_id)
        prog.total_minutes = round(prog.total_minutes + (payload.duration_seconds / 60.0), 2)
        prog.activities_completed += 1
        if payload.lesson_completed:
            prog.lessons_completed += 1
        prog.mastery_score = round(min(100.0, prog.mastery_score + 6.0), 1)
        prog.last_activity_at = datetime.now(timezone.utc)

    db.commit()
    return {
        "session_id": session.id,
        "status": "completed",
        "stars_awarded": payload.stars_earned,
        "total_stars": child.stars,
    }


@router.post("/api/learning/activity")
def log_learning_activity(
    payload: ActivityLogRequest,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, payload.child_id, db)
    mod = db.query(LearningModule).filter(LearningModule.slug == payload.module_slug).first()

    activity = LearningActivity(
        child_id=child.id,
        session_id=payload.session_id,
        module_id=mod.id if mod else None,
        activity_type=payload.activity_type,
        title=payload.title,
        effort_stars=payload.effort_stars,
        completed=True,
        metadata_json=payload.metadata,
    )
    db.add(activity)
    child.stars += payload.effort_stars

    new_badge = None
    if mod:
        prog = _get_or_create_progress(db, child.id, mod.id)
        prog.activities_completed += 1
        prog.total_minutes = round(prog.total_minutes + 2.0, 2)
        prog.mastery_score = round(min(100.0, prog.mastery_score + 5.0), 1)
        prog.last_activity_at = datetime.now(timezone.utc)

        badge_by_slug = {
            "interactive-story-world": "story_explorer",
            "science-explorer": "curious_scientist",
            "creativity-problem-solving": "creative_thinker",
            "daily-growth-coach": "good_habits_champion",
            "brain-maths-academy": "maths_star",
            "english-language-academy": "first_english_convo",
        }
        if mod.slug in badge_by_slug:
            new_badge = award_badge_if_new(db, child, badge_by_slug[mod.slug])

    db.commit()
    return {
        "activity_id": activity.id,
        "stars_awarded": payload.effort_stars,
        "total_stars": child.stars,
        "new_badge": new_badge,
    }


@router.get("/api/learning/daily-challenge/{child_id}")
def get_daily_challenge(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    is_young = child.age_group == "little_explorer"
    return {
        "child_id": child.id,
        "title": "Today's Joyful Explorer Mission" if is_young else "Today's Super Explorer Challenge",
        "no_pressure_note": "Celebrate curiosity and effort — take your time and enjoy!",
        "tasks": [
            {
                "id": "dc-english",
                "module_slug": "english-language-academy",
                "title": "Speak 2 friendly English sentences" if is_young else "Learn 1 new English word and use it in a sentence",
                "stars": 3,
                "emoji": "🗣️",
            },
            {
                "id": "dc-maths",
                "module_slug": "brain-maths-academy",
                "title": "Solve 2 fun counting or shape puzzles" if is_young else "Solve 2 mental maths or word puzzles",
                "stars": 3,
                "emoji": "🧮",
            },
            {
                "id": "dc-kindness",
                "module_slug": "daily-growth-coach",
                "title": "Say 'Thank you' to someone in your family & play outside!",
                "stars": 4,
                "emoji": "💛",
            },
        ],
    }


@router.get("/api/learning/offline-pack/{child_id}")
def get_offline_pack(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    """Downloads safe educational lessons, stories, and quizzes for offline tablet play. Never caches private chats."""
    child = assert_child_access(actor, child_id, db)
    lessons = (
        db.query(Lesson)
        .filter(
            Lesson.is_offline_cached == True,  # noqa: E712
            Lesson.age_group.in_([child.age_group, "all"]),
        )
        .all()
    )
    quizzes = (
        db.query(QuizQuestion)
        .filter(QuizQuestion.age_group.in_([child.age_group, "all"]))
        .all()
    )
    mod_slug_by_id = {m.id: m.slug for m in db.query(LearningModule).all()}
    return {
        "child_id": child.id,
        "age_group": child.age_group,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "lessons": [
            {
                "id": l.id,
                "module_slug": mod_slug_by_id.get(l.module_id, ""),
                "title": l.title,
                "summary": l.summary,
                "content": l.content_json,
            }
            for l in lessons
        ],
        "quizzes": [
            {
                "id": q.id,
                "module_slug": mod_slug_by_id.get(q.module_id, ""),
                "category": q.category,
                "question_text": q.question_text,
                "options": q.options_json,
                "correct_answer": q.correct_answer,
                "hint_text": q.hint_text,
                "explanation_text": q.explanation_text,
            }
            for q in quizzes
        ],
    }


@router.post("/api/learning/offline-sync")
def sync_offline_progress(
    payload: OfflineSyncRequest,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, payload.child_id, db)
    synced_count = 0
    total_stars_added = 0

    for item in payload.items:
        mod = db.query(LearningModule).filter(LearningModule.slug == item.module_slug).first()
        act = LearningActivity(
            child_id=child.id,
            module_id=mod.id if mod else None,
            activity_type=item.activity_type,
            title=item.title,
            effort_stars=min(10, max(0, item.effort_stars)),
            completed=True,
            metadata_json={**item.metadata, "offline_synced": True},
        )
        db.add(act)
        stars = min(10, max(0, item.effort_stars))
        child.stars += stars
        total_stars_added += stars
        if mod:
            prog = _get_or_create_progress(db, child.id, mod.id)
            prog.activities_completed += 1
            prog.total_minutes = round(prog.total_minutes + (item.duration_seconds / 60.0), 2)
            prog.last_activity_at = datetime.now(timezone.utc)
        synced_count += 1

    db.commit()
    return {
        "synced_items": synced_count,
        "stars_awarded": total_stars_added,
        "total_stars": child.stars,
    }
