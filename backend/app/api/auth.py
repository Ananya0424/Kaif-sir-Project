from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    AuthActor,
    create_access_token,
    get_current_actor,
    get_current_parent,
    hash_secret,
    revoke_token,
    verify_secret,
)
from app.models.models import Child, LanguageSetting, Parent
from app.schemas.schemas import (
    AuthTokenResponse,
    ChildSessionRequest,
    ParentLoginRequest,
    ParentRegisterRequest,
    PinVerifyRequest,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_parent(payload: ParentRegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(Parent).filter(Parent.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    settings = get_settings()
    now = datetime.now(timezone.utc)
    parent = Parent(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_secret(payload.password),
        pin_hash=hash_secret(payload.pin) if payload.pin else None,
        consent_accepted=payload.consent_accepted,
        consent_accepted_at=now if payload.consent_accepted else None,
    )
    db.add(parent)
    db.flush()

    db.add(
        LanguageSetting(
            parent_id=parent.id,
            primary_language="en-IN",
            secondary_language="hi",
            regional_language_code=settings.DEFAULT_REGIONAL_LANGUAGE,
            regional_language_name="Punjabi",
            allow_language_switching=True,
        )
    )
    db.commit()

    token = create_access_token(subject=parent.id, role="parent")
    return AuthTokenResponse(
        access_token=token,
        role="parent",
        parent_id=parent.id,
        expires_in_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@router.post("/login", response_model=AuthTokenResponse)
def login_parent(payload: ParentLoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    parent = db.query(Parent).filter(Parent.email == email).first()
    if not parent or not verify_secret(payload.password, parent.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    settings = get_settings()
    token = create_access_token(subject=parent.id, role="parent")
    return AuthTokenResponse(
        access_token=token,
        role="parent",
        parent_id=parent.id,
        expires_in_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@router.post("/logout")
def logout(actor: AuthActor = Depends(get_current_actor)):
    if actor.raw_token:
        revoke_token(actor.raw_token)
    return {"status": "logged_out"}


@router.get("/me")
def get_me(actor: AuthActor = Depends(get_current_actor), db: Session = Depends(get_db)):
    if actor.role == "parent":
        parent = db.query(Parent).filter(Parent.id == actor.parent_id).first()
        if not parent:
            raise HTTPException(status_code=404, detail="Parent not found.")
        return {
            "role": "parent",
            "id": parent.id,
            "email": parent.email,
            "full_name": parent.full_name,
            "consent_accepted": parent.consent_accepted,
        }
    child = db.query(Child).filter(Child.id == actor.child_id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found.")
    return {
        "role": "child",
        "id": child.id,
        "parent_id": child.parent_id,
        "name": child.name,
        "profile_title": child.profile_title,
        "age": child.age,
        "age_group": child.age_group,
        "mascot": child.mascot,
        "device_id": actor.device_id,
    }


@router.get("/profiles-preview")
def get_tablet_profiles_preview(db: Session = Depends(get_db)):
    """
    Returns non-sensitive child profile cards for the Welcome / Profile selector screen
    so a child on a Samsung Galaxy Tab A9 can tap their blue or orange robot to begin.
    Parent controls and settings remain strictly locked behind parent authentication.
    """
    children = db.query(Child).filter(Child.is_active == True).order_by(Child.age.asc()).all()  # noqa: E712
    return {
        "profiles": [
            {
                "id": c.id,
                "name": c.name,
                "profile_title": c.profile_title,
                "age": c.age,
                "age_group": c.age_group,
                "mascot": c.mascot,
                "avatar_color": c.avatar_color,
                "stars": c.stars,
                "device_label": c.device_label,
                "is_paused": c.controls.is_paused if c.controls else False,
            }
            for c in children
        ]
    }


@router.post("/child-session", response_model=AuthTokenResponse)
def start_child_session(payload: ChildSessionRequest, db: Session = Depends(get_db)):
    """Issues a strictly isolated child session token scoped to one child_id and device_id."""
    child = db.query(Child).filter(Child.id == payload.child_id, Child.is_active == True).first()  # noqa: E712
    if not child:
        raise HTTPException(status_code=404, detail="Child profile not found or inactive.")
    if child.controls and child.controls.is_paused:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=child.controls.pause_reason or "Kids AI Buddy is paused by your parent right now. Time for play or rest!",
        )
    settings = get_settings()
    token = create_access_token(
        subject=child.id,
        role="child",
        extra_claims={
            "parent_id": child.parent_id,
            "device_id": payload.device_id,
        },
    )
    return AuthTokenResponse(
        access_token=token,
        role="child",
        parent_id=child.parent_id,
        child_id=child.id,
        expires_in_minutes=settings.CHILD_SESSION_EXPIRE_MINUTES,
    )


@router.post("/verify-pin")
def verify_parent_pin(
    payload: PinVerifyRequest,
    parent: Parent = Depends(get_current_parent),
):
    if not parent.pin_hash or not verify_secret(payload.pin, parent.pin_hash):
        raise HTTPException(status_code=403, detail="Incorrect Parent PIN.")
    return {"verified": True}
