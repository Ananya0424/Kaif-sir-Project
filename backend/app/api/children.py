from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import AuthActor, assert_child_access, get_current_actor, get_current_parent
from app.models.models import (
    Achievement,
    Child,
    ChildSetting,
    LearningModule,
    LearningProgress,
    Parent,
    ParentControl,
    VoiceSetting,
)
from app.schemas.schemas import (
    ChildCreateRequest,
    ChildSettingsUpdateRequest,
    ChildSummary,
    ChildUpdateRequest,
)

router = APIRouter(prefix="/api/children", tags=["Children"])


def _serialize_child(child: Child) -> ChildSummary:
    return ChildSummary(
        id=child.id,
        name=child.name,
        profile_title=child.profile_title,
        age=child.age,
        age_group=child.age_group,
        mascot=child.mascot,
        avatar_color=child.avatar_color,
        device_label=child.device_label,
        learning_level=child.learning_level,
        stars=child.stars,
        is_active=child.is_active,
        preferred_language=child.settings.preferred_language if child.settings else "en-IN",
        is_paused=child.controls.is_paused if child.controls else False,
        daily_limit_minutes=child.controls.daily_limit_minutes if child.controls else 30,
        suggested_session_minutes=child.controls.suggested_session_minutes if child.controls else 10,
    )


@router.get("", response_model=list[ChildSummary])
def list_children(
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    if actor.role == "child":
        # Strictly isolate: child actor can only see their own profile
        child = db.query(Child).filter(Child.id == actor.child_id).first()
        return [_serialize_child(child)] if child else []

    children = (
        db.query(Child)
        .filter(Child.parent_id == actor.parent_id)
        .order_by(Child.age.asc())
        .all()
    )
    return [_serialize_child(c) for c in children]


@router.post("", response_model=ChildSummary, status_code=status.HTTP_201_CREATED)
def create_child(
    payload: ChildCreateRequest,
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    age_group = "little_explorer" if payload.age <= 5 else "super_explorer"
    profile_title = payload.profile_title or (
        "Little Explorer" if age_group == "little_explorer" else "Super Explorer"
    )
    mascot = payload.mascot or ("blue_robot" if age_group == "little_explorer" else "orange_robot")
    avatar_color = "#3B82F6" if mascot == "blue_robot" else "#F97316"

    child = Child(
        parent_id=parent.id,
        name=payload.name.strip(),
        profile_title=profile_title,
        age=payload.age,
        age_group=age_group,
        mascot=mascot,
        avatar_color=avatar_color,
        device_label=payload.device_label,
        learning_level=payload.learning_level,
        stars=0,
    )
    db.add(child)
    db.flush()

    modules = db.query(LearningModule).all()
    all_slugs = [m.slug for m in modules]

    db.add(
        ChildSetting(
            child_id=child.id,
            preferred_language=payload.preferred_language,
            secondary_language="hi",
            difficulty_level=1 if age_group == "little_explorer" else 2,
        )
    )
    db.add(
        ParentControl(
            child_id=child.id,
            daily_limit_minutes=25 if payload.age <= 5 else 35,
            suggested_session_minutes=8 if payload.age <= 5 else 12,
            enabled_modules_json=all_slugs,
            module_limits_json={s: 15 for s in all_slugs},
            is_paused=False,
            strict_safety_mode=True,
        )
    )
    db.add(
        VoiceSetting(
            child_id=child.id,
            speaking_rate=0.88 if payload.age <= 5 else 0.94,
            push_to_talk_only=True,
            store_raw_audio=False,
        )
    )
    for m in modules:
        db.add(LearningProgress(child_id=child.id, module_id=m.id))

    db.commit()
    db.refresh(child)
    return _serialize_child(child)


@router.get("/{child_id}", response_model=ChildSummary)
def get_child(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    return _serialize_child(child)


@router.patch("/{child_id}", response_model=ChildSummary)
def update_child(
    child_id: str,
    payload: ChildUpdateRequest,
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    child = db.query(Child).filter(Child.id == child_id, Child.parent_id == parent.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child profile not found.")

    if payload.name is not None:
        child.name = payload.name.strip()
    if payload.age is not None:
        child.age = payload.age
        child.age_group = "little_explorer" if payload.age <= 5 else "super_explorer"
    if payload.profile_title is not None:
        child.profile_title = payload.profile_title
    if payload.mascot is not None:
        child.mascot = payload.mascot
        child.avatar_color = "#3B82F6" if payload.mascot == "blue_robot" else "#F97316"
    if payload.device_label is not None:
        child.device_label = payload.device_label
    if payload.learning_level is not None:
        child.learning_level = payload.learning_level
    if payload.is_active is not None:
        child.is_active = payload.is_active

    db.commit()
    db.refresh(child)
    return _serialize_child(child)


@router.get("/{child_id}/settings")
def get_child_settings(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    cs = child.settings
    if not cs:
        raise HTTPException(status_code=404, detail="Child settings not found.")
    return {
        "child_id": child.id,
        "preferred_language": cs.preferred_language,
        "secondary_language": cs.secondary_language,
        "subtitles_enabled": cs.subtitles_enabled,
        "auto_read_aloud": cs.auto_read_aloud,
        "hint_first_mode": cs.hint_first_mode,
        "sound_effects_enabled": cs.sound_effects_enabled,
        "difficulty_level": cs.difficulty_level,
    }


@router.patch("/{child_id}/settings")
def update_child_settings(
    child_id: str,
    payload: ChildSettingsUpdateRequest,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    """Allows child-safe preferences (subtitles, read-aloud, language switch) while keeping parental limits locked."""
    child = assert_child_access(actor, child_id, db)
    cs = child.settings
    if not cs:
        raise HTTPException(status_code=404, detail="Child settings not found.")

    if payload.preferred_language is not None:
        cs.preferred_language = payload.preferred_language
    if payload.secondary_language is not None:
        cs.secondary_language = payload.secondary_language
    if payload.subtitles_enabled is not None:
        cs.subtitles_enabled = payload.subtitles_enabled
    if payload.auto_read_aloud is not None:
        cs.auto_read_aloud = payload.auto_read_aloud
    if payload.hint_first_mode is not None:
        cs.hint_first_mode = payload.hint_first_mode
    if payload.sound_effects_enabled is not None:
        cs.sound_effects_enabled = payload.sound_effects_enabled
    if payload.difficulty_level is not None and actor.role == "parent":
        cs.difficulty_level = payload.difficulty_level

    db.commit()
    db.refresh(cs)
    return {
        "child_id": child.id,
        "preferred_language": cs.preferred_language,
        "secondary_language": cs.secondary_language,
        "subtitles_enabled": cs.subtitles_enabled,
        "auto_read_aloud": cs.auto_read_aloud,
        "hint_first_mode": cs.hint_first_mode,
        "sound_effects_enabled": cs.sound_effects_enabled,
        "difficulty_level": cs.difficulty_level,
    }


@router.get("/{child_id}/achievements")
def get_child_achievements(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    earned = (
        db.query(Achievement)
        .filter(Achievement.child_id == child.id)
        .order_by(Achievement.earned_at.desc())
        .all()
    )
    return {
        "child_id": child.id,
        "total_stars": child.stars,
        "achievements": [
            {
                "id": a.id,
                "badge_code": a.badge_code,
                "title": a.title,
                "description": a.description,
                "icon": a.icon,
                "stars_awarded": a.stars_awarded,
                "earned_at": a.earned_at.isoformat(),
            }
            for a in earned
        ],
    }
