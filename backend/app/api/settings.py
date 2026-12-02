from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import AuthActor, assert_child_access, get_current_actor, get_current_parent
from app.models.models import Child, LanguageSetting, Parent, VoiceSetting
from app.schemas.schemas import LanguageSettingsUpdateRequest, VoiceSettingsUpdateRequest
from app.services.content.language_catalog import (
    LANGUAGE_BY_CODE,
    LANGUAGE_CATALOG,
    get_regional_languages,
)

router = APIRouter(prefix="/api/settings", tags=["Language & Voice Settings"])


@router.get("/languages")
def get_languages(
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    """Returns active family language configuration plus full extensible regional Indian language catalog."""
    cfg = db.query(LanguageSetting).filter(LanguageSetting.parent_id == actor.parent_id).first()
    active_regional = cfg.regional_language_code if cfg else "pa"
    reg_spec = LANGUAGE_BY_CODE.get(active_regional, LANGUAGE_BY_CODE["pa"])

    active_languages = [
        LANGUAGE_BY_CODE["en-IN"],
        LANGUAGE_BY_CODE["hi"],
        reg_spec,
    ]
    return {
        "active_configuration": {
            "primary_language": cfg.primary_language if cfg else "en-IN",
            "secondary_language": cfg.secondary_language if cfg else "hi",
            "regional_language_code": active_regional,
            "regional_language_name": reg_spec["name"],
            "regional_native_name": reg_spec["native_name"],
            "is_demo_default": active_regional == "pa",
            "allow_language_switching": cfg.allow_language_switching if cfg else True,
        },
        "active_languages": [
            {
                "code": l["code"],
                "name": l["name"],
                "native_name": l["native_name"],
                "bcp47": l["bcp47"],
                "category": l["category"],
            }
            for l in active_languages
        ],
        "regional_catalog": [
            {
                "code": l["code"],
                "name": l["name"],
                "native_name": l["native_name"],
                "bcp47": l["bcp47"],
                "demo_default": l["demo_default"],
            }
            for l in get_regional_languages()
        ],
        "full_catalog_count": len(LANGUAGE_CATALOG),
    }


@router.patch("/language")
def update_language_settings(
    payload: LanguageSettingsUpdateRequest,
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    cfg = db.query(LanguageSetting).filter(LanguageSetting.parent_id == parent.id).first()
    if not cfg:
        cfg = LanguageSetting(parent_id=parent.id)
        db.add(cfg)

    if payload.primary_language is not None:
        if payload.primary_language not in LANGUAGE_BY_CODE:
            raise HTTPException(status_code=400, detail="Unsupported primary language code.")
        cfg.primary_language = payload.primary_language

    if payload.secondary_language is not None:
        if payload.secondary_language not in LANGUAGE_BY_CODE:
            raise HTTPException(status_code=400, detail="Unsupported secondary language code.")
        cfg.secondary_language = payload.secondary_language

    if payload.regional_language_code is not None:
        spec = LANGUAGE_BY_CODE.get(payload.regional_language_code)
        if not spec or spec["category"] != "regional":
            raise HTTPException(status_code=400, detail="Unsupported regional Indian language code.")
        cfg.regional_language_code = spec["code"]
        cfg.regional_language_name = spec["name"]

    if payload.allow_language_switching is not None:
        cfg.allow_language_switching = payload.allow_language_switching

    db.commit()
    db.refresh(cfg)
    return {
        "status": "updated",
        "primary_language": cfg.primary_language,
        "secondary_language": cfg.secondary_language,
        "regional_language_code": cfg.regional_language_code,
        "regional_language_name": cfg.regional_language_name,
        "allow_language_switching": cfg.allow_language_switching,
    }


@router.get("/voice/{child_id}")
def get_voice_settings(
    child_id: str,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    vs = child.voice_setting
    if not vs:
        raise HTTPException(status_code=404, detail="Voice settings not found.")
    return {
        "child_id": child.id,
        "stt_provider": vs.stt_provider,
        "tts_provider": vs.tts_provider,
        "voice_name_en": vs.voice_name_en,
        "voice_name_hi": vs.voice_name_hi,
        "voice_name_regional": vs.voice_name_regional,
        "speaking_rate": vs.speaking_rate,
        "pitch": vs.pitch,
        "push_to_talk_only": vs.push_to_talk_only,
        "store_raw_audio": vs.store_raw_audio,
    }


@router.patch("/voice")
def update_voice_settings(
    payload: VoiceSettingsUpdateRequest,
    parent: Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    child = db.query(Child).filter(Child.id == payload.child_id, Child.parent_id == parent.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found.")
    vs = child.voice_setting
    if not vs:
        vs = VoiceSetting(child_id=child.id)
        db.add(vs)

    if payload.stt_provider is not None:
        vs.stt_provider = payload.stt_provider
    if payload.tts_provider is not None:
        vs.tts_provider = payload.tts_provider
    if payload.voice_name_en is not None:
        vs.voice_name_en = payload.voice_name_en
    if payload.voice_name_hi is not None:
        vs.voice_name_hi = payload.voice_name_hi
    if payload.voice_name_regional is not None:
        vs.voice_name_regional = payload.voice_name_regional
    if payload.speaking_rate is not None:
        vs.speaking_rate = payload.speaking_rate
    if payload.pitch is not None:
        vs.pitch = payload.pitch
    if payload.push_to_talk_only is not None:
        vs.push_to_talk_only = payload.push_to_talk_only
    if payload.store_raw_audio is not None:
        # Privacy guardrail: warn/default false unless explicitly toggled
        vs.store_raw_audio = False if not payload.store_raw_audio else True

    db.commit()
    db.refresh(vs)
    return {
        "status": "updated",
        "child_id": child.id,
        "stt_provider": vs.stt_provider,
        "tts_provider": vs.tts_provider,
        "speaking_rate": vs.speaking_rate,
        "pitch": vs.pitch,
        "push_to_talk_only": vs.push_to_talk_only,
        "store_raw_audio": vs.store_raw_audio,
    }
