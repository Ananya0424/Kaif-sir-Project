from __future__ import annotations

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.progress import _build_period_summary
from app.core.database import get_db
from app.core.security import get_current_parent
from app.models.models import (
    Achievement,
    Child,
    Conversation,
    LanguageSetting,
    LearningActivity,
    LearningModule,
    LearningProgress,
    LearningSession,
    Parent,
    ParentControl,
    QuizAttempt,
    SafetyEvent,
    VocabularyProgress,
)
from app.schemas.schemas import ConsentUpdateRequest, ParentControlsUpdateRequest

router = APIRouter(prefix="/api/parent", tags=["Parent Command Centre"])


@router.get("/dashboard")
def get_parent_dashboard(
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    children = (
        db.query(Child)
        .filter(Child.parent_id == parent.id)
        .order_by(Child.age.asc())
        .all()
    )
    modules = {m.id: m for m in db.query(LearningModule).all()}
    lang_cfg = db.query(LanguageSetting).filter(LanguageSetting.parent_id == parent.id).first()

    child_cards = []
    child_ids = [c.id for c in children]

    for c in children:
        daily = _build_period_summary(db, c.id, days=1)
        weekly = _build_period_summary(db, c.id, days=7)
        prog_rows = db.query(LearningProgress).filter(LearningProgress.child_id == c.id).all()
        achievements = (
            db.query(Achievement)
            .filter(Achievement.child_id == c.id)
            .order_by(Achievement.earned_at.desc())
            .all()
        )
        vocab_count = db.query(VocabularyProgress).filter(VocabularyProgress.child_id == c.id).count()
        unack_safety = (
            db.query(SafetyEvent)
            .filter(SafetyEvent.child_id == c.id, SafetyEvent.acknowledged == False)  # noqa: E712
            .count()
        )
        child_cards.append(
            {
                "id": c.id,
                "name": c.name,
                "profile_title": c.profile_title,
                "age": c.age,
                "age_group": c.age_group,
                "mascot": c.mascot,
                "device_label": c.device_label,
                "learning_level": c.learning_level,
                "stars": c.stars,
                "preferred_language": c.settings.preferred_language if c.settings else "en-IN",
                "daily_learning_minutes": daily["total_minutes"],
                "weekly_learning_minutes": weekly["total_minutes"],
                "daily_activities": daily["activities_completed"],
                "weekly_activities": weekly["activities_completed"],
                "quiz_accuracy_percent": weekly["quiz_accuracy_percent"],
                "vocabulary_count": vocab_count,
                "unacknowledged_safety_alerts": unack_safety,
                "controls": {
                    "daily_limit_minutes": c.controls.daily_limit_minutes if c.controls else 30,
                    "suggested_session_minutes": c.controls.suggested_session_minutes if c.controls else 10,
                    "enabled_modules": c.controls.enabled_modules_json if c.controls else [],
                    "module_limits": c.controls.module_limits_json if c.controls else {},
                    "is_paused": c.controls.is_paused if c.controls else False,
                    "pause_reason": c.controls.pause_reason if c.controls else None,
                    "strict_safety_mode": c.controls.strict_safety_mode if c.controls else True,
                    "data_retention_days": c.controls.data_retention_days if c.controls else 30,
                    "allow_microphone": c.controls.allow_microphone if c.controls else True,
                    "quiet_hours_start": c.controls.quiet_hours_start if c.controls else None,
                    "quiet_hours_end": c.controls.quiet_hours_end if c.controls else None,
                },
                "subjects": [
                    {
                        "module_slug": modules[p.module_id].slug,
                        "module_name": modules[p.module_id].name,
                        "short_title": modules[p.module_id].short_title,
                        "lessons_completed": p.lessons_completed,
                        "activities_completed": p.activities_completed,
                        "quizzes_taken": p.quizzes_taken,
                        "quizzes_correct": p.quizzes_correct,
                        "total_minutes": p.total_minutes,
                        "mastery_score": p.mastery_score,
                    }
                    for p in prog_rows
                    if p.module_id in modules
                ],
                "achievements": [
                    {
                        "badge_code": a.badge_code,
                        "title": a.title,
                        "icon": a.icon,
                        "stars_awarded": a.stars_awarded,
                        "earned_at": a.earned_at.isoformat(),
                    }
                    for a in achievements
                ],
            }
        )

    safety_alerts = []
    if child_ids:
        events = (
            db.query(SafetyEvent)
            .filter(SafetyEvent.child_id.in_(child_ids))
            .order_by(SafetyEvent.created_at.desc())
            .limit(20)
            .all()
        )
        name_map = {c.id: c.name for c in children}
        safety_alerts = [
            {
                "id": e.id,
                "child_id": e.child_id,
                "child_name": name_map.get(e.child_id, "Child"),
                "severity": e.severity,
                "category": e.category,
                "trigger_summary": e.trigger_summary,
                "action_taken": e.action_taken,
                "acknowledged": e.acknowledged,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ]

    return {
        "parent": {
            "id": parent.id,
            "email": parent.email,
            "full_name": parent.full_name,
            "consent_accepted": parent.consent_accepted,
            "consent_accepted_at": parent.consent_accepted_at.isoformat() if parent.consent_accepted_at else None,
        },
        "language_settings": {
            "primary_language": lang_cfg.primary_language if lang_cfg else "en-IN",
            "secondary_language": lang_cfg.secondary_language if lang_cfg else "hi",
            "regional_language_code": lang_cfg.regional_language_code if lang_cfg else "pa",
            "regional_language_name": lang_cfg.regional_language_name if lang_cfg else "Punjabi",
            "allow_language_switching": lang_cfg.allow_language_switching if lang_cfg else True,
        },
        "children": child_cards,
        "safety_events": safety_alerts,
        "privacy_notice": (
            "ZAK & AK AI Buddy is designed with Indian DPDP Act child-data principles: "
            "minimal data collection, zero raw audio storage by default, no ads/tracking, "
            "strict child profile isolation, and parent-controlled export & deletion."
        ),
    }


@router.get("/controls/{child_id}")
def get_controls(
    child_id: str,
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    child = db.query(Child).filter(Child.id == child_id, Child.parent_id == parent.id).first()
    if not child or not child.controls:
        raise HTTPException(status_code=404, detail="Controls not found for child.")
    ctrl = child.controls
    return {
        "child_id": child.id,
        "daily_limit_minutes": ctrl.daily_limit_minutes,
        "suggested_session_minutes": ctrl.suggested_session_minutes,
        "enabled_modules": ctrl.enabled_modules_json,
        "module_limits": ctrl.module_limits_json,
        "is_paused": ctrl.is_paused,
        "pause_reason": ctrl.pause_reason,
        "strict_safety_mode": ctrl.strict_safety_mode,
        "data_retention_days": ctrl.data_retention_days,
        "allow_microphone": ctrl.allow_microphone,
        "quiet_hours_start": ctrl.quiet_hours_start,
        "quiet_hours_end": ctrl.quiet_hours_end,
    }


@router.patch("/controls")
def update_parent_controls(
    payload: ParentControlsUpdateRequest,
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    child = db.query(Child).filter(Child.id == payload.child_id, Child.parent_id == parent.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child profile not found.")
    ctrl = child.controls
    if not ctrl:
        ctrl = ParentControl(child_id=child.id)
        db.add(ctrl)

    if payload.daily_limit_minutes is not None:
        ctrl.daily_limit_minutes = payload.daily_limit_minutes
    if payload.suggested_session_minutes is not None:
        ctrl.suggested_session_minutes = payload.suggested_session_minutes
    if payload.enabled_modules is not None:
        ctrl.enabled_modules_json = payload.enabled_modules
    if payload.module_limits is not None:
        ctrl.module_limits_json = payload.module_limits
    if payload.is_paused is not None:
        ctrl.is_paused = payload.is_paused
    if payload.pause_reason is not None:
        ctrl.pause_reason = payload.pause_reason
    if payload.strict_safety_mode is not None:
        ctrl.strict_safety_mode = payload.strict_safety_mode
    if payload.data_retention_days is not None:
        ctrl.data_retention_days = payload.data_retention_days
    if payload.allow_microphone is not None:
        ctrl.allow_microphone = payload.allow_microphone
    if payload.quiet_hours_start is not None:
        ctrl.quiet_hours_start = payload.quiet_hours_start
    if payload.quiet_hours_end is not None:
        ctrl.quiet_hours_end = payload.quiet_hours_end

    db.commit()
    db.refresh(ctrl)
    return {
        "status": "updated",
        "child_id": child.id,
        "daily_limit_minutes": ctrl.daily_limit_minutes,
        "suggested_session_minutes": ctrl.suggested_session_minutes,
        "enabled_modules": ctrl.enabled_modules_json,
        "is_paused": ctrl.is_paused,
        "strict_safety_mode": ctrl.strict_safety_mode,
        "data_retention_days": ctrl.data_retention_days,
        "allow_microphone": ctrl.allow_microphone,
    }


@router.get("/safety-events")
def list_safety_events(
    child_id: str | None = Query(default=None),
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    children = db.query(Child).filter(Child.parent_id == parent.id).all()
    allowed_ids = {c.id: c.name for c in children}
    if child_id and child_id not in allowed_ids:
        raise HTTPException(status_code=403, detail="Unauthorized child_id.")

    target_ids = [child_id] if child_id else list(allowed_ids.keys())
    if not target_ids:
        return {"events": []}

    events = (
        db.query(SafetyEvent)
        .filter(SafetyEvent.child_id.in_(target_ids))
        .order_by(SafetyEvent.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "events": [
            {
                "id": e.id,
                "child_id": e.child_id,
                "child_name": allowed_ids.get(e.child_id, "Child"),
                "severity": e.severity,
                "category": e.category,
                "trigger_summary": e.trigger_summary,
                "action_taken": e.action_taken,
                "acknowledged": e.acknowledged,
                "acknowledged_at": e.acknowledged_at.isoformat() if e.acknowledged_at else None,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ]
    }


@router.post("/safety-events/{event_id}/acknowledge")
def acknowledge_safety_event(
    event_id: str,
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    event = db.query(SafetyEvent).filter(SafetyEvent.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Safety event not found.")
    child = db.query(Child).filter(Child.id == event.child_id, Child.parent_id == parent.id).first()
    if not child:
        raise HTTPException(status_code=403, detail="Not authorized for this safety event.")
    event.acknowledged = True
    event.acknowledged_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": event.id, "acknowledged": True}


@router.get("/export/{child_id}")
def export_child_data(
    child_id: str,
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    """Exports all educational records for a child as portable JSON for parental transparency."""
    child = db.query(Child).filter(Child.id == child_id, Child.parent_id == parent.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found.")

    progress = db.query(LearningProgress).filter(LearningProgress.child_id == child.id).all()
    vocab = db.query(VocabularyProgress).filter(VocabularyProgress.child_id == child.id).all()
    achievements = db.query(Achievement).filter(Achievement.child_id == child.id).all()
    activities = db.query(LearningActivity).filter(LearningActivity.child_id == child.id).all()
    safety_events = db.query(SafetyEvent).filter(SafetyEvent.child_id == child.id).all()

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "child": {
            "id": child.id,
            "name": child.name,
            "age": child.age,
            "age_group": child.age_group,
            "stars": child.stars,
        },
        "progress": [
            {
                "module_id": p.module_id,
                "lessons_completed": p.lessons_completed,
                "activities_completed": p.activities_completed,
                "quizzes_taken": p.quizzes_taken,
                "quizzes_correct": p.quizzes_correct,
                "total_minutes": p.total_minutes,
                "mastery_score": p.mastery_score,
            }
            for p in progress
        ],
        "vocabulary": [
            {"word": v.word, "language": v.language, "meaning": v.meaning, "mastery_level": v.mastery_level}
            for v in vocab
        ],
        "achievements": [
            {"badge_code": a.badge_code, "title": a.title, "earned_at": a.earned_at.isoformat()}
            for a in achievements
        ],
        "activities_count": len(activities),
        "safety_events_count": len(safety_events),
    }


@router.delete("/data/{child_id}")
def delete_child_learning_history(
    child_id: str,
    scope: str = Query(default="conversations", pattern="^(conversations|all_history)$"),
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    """Deletes stored conversation logs or full learning history for a child on parent request."""
    child = db.query(Child).filter(Child.id == child_id, Child.parent_id == parent.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found.")

    deleted_conversations = db.query(Conversation).filter(Conversation.child_id == child.id).delete()
    deleted_sessions = 0
    deleted_activities = 0

    if scope == "all_history":
        deleted_activities = db.query(LearningActivity).filter(LearningActivity.child_id == child.id).delete()
        db.query(QuizAttempt).filter(QuizAttempt.child_id == child.id).delete()
        deleted_sessions = db.query(LearningSession).filter(LearningSession.child_id == child.id).delete()
        db.query(SafetyEvent).filter(SafetyEvent.child_id == child.id).delete()
        for p in db.query(LearningProgress).filter(LearningProgress.child_id == child.id).all():
            p.lessons_completed = 0
            p.activities_completed = 0
            p.quizzes_taken = 0
            p.quizzes_correct = 0
            p.total_minutes = 0.0
            p.mastery_score = 0.0

    db.commit()
    return {
        "status": "deleted",
        "child_id": child.id,
        "scope": scope,
        "deleted_conversations": deleted_conversations,
        "deleted_activities": deleted_activities,
        "deleted_sessions": deleted_sessions,
    }


@router.post("/retention-cleanup")
def run_retention_cleanup(
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    """Deletes conversation history older than each child's configured data_retention_days."""
    children = db.query(Child).filter(Child.parent_id == parent.id).all()
    removed = 0
    for c in children:
        days = c.controls.data_retention_days if c.controls else 30
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        removed += (
            db.query(Conversation)
            .filter(Conversation.child_id == c.id, Conversation.created_at < cutoff)
            .delete()
        )
    db.commit()
    return {"status": "cleaned", "removed_conversations": removed}


@router.post("/consent")
def update_parent_consent(
    payload: ConsentUpdateRequest,
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    parent.consent_accepted = payload.consent_accepted
    parent.consent_accepted_at = datetime.now(timezone.utc) if payload.consent_accepted else None
    db.commit()
    return {
        "consent_accepted": parent.consent_accepted,
        "consent_accepted_at": parent.consent_accepted_at.isoformat() if parent.consent_accepted_at else None,
    }
