from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.learning import award_badge_if_new
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import AuthActor, assert_child_access, get_current_actor
from app.models.models import (
    Child,
    Conversation,
    LanguageSetting,
    LearningModule,
    LearningProgress,
    LearningSession,
    SafetyEvent,
)
from app.schemas.schemas import AIChatRequest, AIChatResponse, VoiceSpeakRequest
from app.services.ai.orchestrator import AIOrchestrator
from app.services.safety.safety_engine import ChildSafetyEngine
from app.services.voice.providers import VoiceEngine

router = APIRouter(prefix="/api/ai", tags=["AI & Voicebot"])

safety_engine = ChildSafetyEngine()
ai_orchestrator = AIOrchestrator()
voice_engine = VoiceEngine()


def _today_usage_minutes(db: Session, child_id: str) -> float:
    start_of_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    sessions = (
        db.query(LearningSession)
        .filter(LearningSession.child_id == child_id, LearningSession.started_at >= start_of_day)
        .all()
    )
    total_sec = sum(s.duration_seconds for s in sessions)
    return round(total_sec / 60.0, 1)


def _process_child_turn(
    db: Session,
    child: Child,
    message: str,
    module_slug: str,
    requested_language: Optional[str],
    session_id: Optional[str],
    lesson_context: Optional[str],
) -> AIChatResponse:
    # 1. Parent controls enforcement (paused or daily limit)
    if child.controls and child.controls.is_paused:
        raise HTTPException(
            status_code=403,
            detail=child.controls.pause_reason or "Kids AI Buddy is paused by your parent right now.",
        )

    usage_warning = None
    if child.controls:
        used_today = _today_usage_minutes(db, child.id)
        if used_today >= child.controls.daily_limit_minutes:
            usage_warning = (
                f"You did awesome learning today ({used_today:.0f} mins)! "
                "Let us wrap up soon and go play outside or chat with Mummy and Papa!"
            )

    # 2. Language resolution (English, Hindi, or Parent-configured Regional Indian Language)
    lang_cfg = db.query(LanguageSetting).filter(LanguageSetting.parent_id == child.parent_id).first()
    regional_code = lang_cfg.regional_language_code if lang_cfg else "pa"
    preferred_lang = requested_language or (child.settings.preferred_language if child.settings else "en-IN")
    detected_lang = voice_engine.lang_detector.detect(
        message,
        configured_regional_code=regional_code,
        fallback=preferred_lang,
    )
    reply_language = detected_lang if (lang_cfg is None or lang_cfg.allow_language_switching) else preferred_lang

    mod = db.query(LearningModule).filter(LearningModule.slug == module_slug).first()

    # 3. Backend Child Safety Check (Mandatory BEFORE AI call)
    in_safety = safety_engine.check_input(message, child.age, language=reply_language)
    if not in_safety.allowed:
        if in_safety.should_notify_parent:
            db.add(
                SafetyEvent(
                    child_id=child.id,
                    severity=in_safety.severity,
                    category=in_safety.category,
                    trigger_summary=in_safety.summary_for_parent,
                    action_taken=in_safety.action_taken,
                )
            )
        # Do NOT store raw PII in conversation logs!
        safe_logged_text = "[redacted private info]" if in_safety.category == "pii_attempt" else message[:200]
        db.add(
            Conversation(
                child_id=child.id,
                session_id=session_id,
                module_id=mod.id if mod else None,
                role="child",
                content=safe_logged_text,
                language=detected_lang,
                intent="safety",
                provider_mode=get_settings().active_ai_mode,
                safety_flagged=True,
            )
        )
        db.add(
            Conversation(
                child_id=child.id,
                session_id=session_id,
                module_id=mod.id if mod else None,
                role="assistant",
                content=in_safety.safe_reply or "",
                language=reply_language,
                intent="safety",
                provider_mode="safety_engine",
                safety_flagged=True,
            )
        )
        db.commit()
        return AIChatResponse(
            reply_text=in_safety.safe_reply or "",
            captions=in_safety.safe_reply or "",
            detected_language=detected_lang,
            reply_language=reply_language,
            intent="safety",
            module_slug=module_slug,
            provider_mode="safety_engine",
            safety_status=in_safety.status,
            show_parent_help=in_safety.show_parent_help,
            follow_up_prompts=["Explore Space", "Hear a happy story", "Play Maths Games"],
            session_id=session_id,
            usage_warning=usage_warning,
        )

    # 4. Load recent session-level context (strictly isolated to this child_id)
    recent_q = (
        db.query(Conversation)
        .filter(Conversation.child_id == child.id, Conversation.safety_flagged == False)  # noqa: E712
    )
    if session_id:
        recent_q = recent_q.filter(Conversation.session_id == session_id)
    recent_msgs = recent_q.order_by(Conversation.created_at.desc()).limit(6).all()
    history = [{"role": m.role, "content": m.content} for m in reversed(recent_msgs)]

    # 5. Generate age-appropriate, module-aware reply via Central AI Orchestrator
    ai_res = ai_orchestrator.generate_reply(
        child_name=child.name,
        child_age=child.age,
        age_group=child.age_group,
        module_slug=module_slug,
        message=message,
        reply_language=reply_language,
        regional_language_code=regional_code,
        learning_level=child.learning_level,
        history=history,
        lesson_context=lesson_context,
    )

    # 6. Post-output Safety Check
    out_safety = safety_engine.check_output(ai_res.reply_text, child.age)
    final_reply = ai_res.reply_text if out_safety.allowed else (out_safety.safe_reply or ai_res.reply_text)
    final_status = "safe" if out_safety.allowed else out_safety.status

    # 7. Persist educational turn & update progress (skip permanent memory of emotional distress)
    db.add(
        Conversation(
            child_id=child.id,
            session_id=session_id,
            module_id=mod.id if mod else None,
            role="child",
            content=message,
            language=detected_lang,
            intent=ai_res.intent,
            provider_mode=ai_res.provider_mode,
            safety_flagged=False,
        )
    )
    db.add(
        Conversation(
            child_id=child.id,
            session_id=session_id,
            module_id=mod.id if mod else None,
            role="assistant",
            content=final_reply,
            language=reply_language,
            intent=ai_res.intent,
            provider_mode=ai_res.provider_mode,
            safety_flagged=False,
        )
    )

    stars_awarded = 1
    child.stars += stars_awarded
    new_badge = None
    if mod:
        prog = (
            db.query(LearningProgress)
            .filter(LearningProgress.child_id == child.id, LearningProgress.module_id == mod.id)
            .first()
        )
        if not prog:
            prog = LearningProgress(child_id=child.id, module_id=mod.id)
            db.add(prog)
        prog.activities_completed += 1
        prog.total_minutes = round(prog.total_minutes + 0.5, 2)
        prog.mastery_score = round(min(100.0, prog.mastery_score + 2.0), 1)
        prog.last_activity_at = datetime.now(timezone.utc)

        if mod.slug in ("ai-conversation-buddy", "english-language-academy"):
            new_badge = award_badge_if_new(db, child, "first_english_convo")
        elif mod.slug == "creativity-problem-solving":
            new_badge = award_badge_if_new(db, child, "creative_thinker")

    db.commit()

    return AIChatResponse(
        reply_text=final_reply,
        captions=final_reply,
        detected_language=detected_lang,
        reply_language=reply_language,
        intent=ai_res.intent,
        module_slug=module_slug,
        provider_mode=ai_res.provider_mode,
        safety_status=final_status,
        show_parent_help=False,
        follow_up_prompts=ai_res.follow_up_prompts,
        grammar_tip=ai_res.grammar_tip,
        hint=ai_res.hint,
        stars_awarded=stars_awarded,
        new_badge=new_badge,
        session_id=session_id,
        usage_warning=usage_warning,
    )


@router.get("/status")
def get_ai_and_voice_status():
    settings = get_settings()
    return {
        "ai_mode": settings.active_ai_mode,
        "openai_configured": settings.has_openai_key,
        "chat_model": settings.OPENAI_CHAT_MODEL if settings.has_openai_key else "educational-mock-v1",
        "stt_provider": "openai_whisper" if settings.has_openai_key else "browser_webspeech_or_mock",
        "tts_provider": "openai_tts" if settings.has_openai_key else "browser_webspeech",
        "store_raw_audio": settings.STORE_RAW_AUDIO,
        "notice": (
            "Connected to OpenAI API for chat, moderation, Whisper STT, and TTS."
            if settings.has_openai_key
            else "Running in transparent Educational Mock Mode + Browser Web Speech Voice Mode (set OPENAI_API_KEY in .env to enable cloud OpenAI chat/Whisper/TTS)."
        ),
    }


@router.post("/chat", response_model=AIChatResponse)
def ai_chat(
    payload: AIChatRequest,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, payload.child_id, db)
    return _process_child_turn(
        db=db,
        child=child,
        message=payload.message,
        module_slug=payload.module_slug,
        requested_language=payload.language,
        session_id=payload.session_id,
        lesson_context=payload.lesson_context,
    )


@router.post("/voice/transcribe")
async def voice_transcribe(
    child_id: str = Form(...),
    language_hint: str = Form(default="en-IN"),
    audio: UploadFile = File(...),
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, child_id, db)
    if child.controls and not child.controls.allow_microphone:
        raise HTTPException(status_code=403, detail="Microphone is disabled in Parent Controls.")

    # Process audio strictly in-memory; NEVER persist raw audio files by default
    audio_bytes = await audio.read()
    lang_cfg = db.query(LanguageSetting).filter(LanguageSetting.parent_id == child.parent_id).first()
    regional_code = lang_cfg.regional_language_code if lang_cfg else "pa"
    stt_override = child.voice_setting.stt_provider if child.voice_setting else None

    result = voice_engine.transcribe(
        audio_bytes=audio_bytes,
        filename=audio.filename or "recording.webm",
        language_hint=language_hint,
        provider_override=stt_override,
        configured_regional_code=regional_code,
    )
    return {
        "text": result.text,
        "detected_language": result.detected_language,
        "provider": result.provider,
        "confidence": result.confidence,
        "warning": result.warning,
        "raw_audio_stored": False,
    }


@router.post("/voice/speak")
def voice_speak(
    payload: VoiceSpeakRequest,
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    child = assert_child_access(actor, payload.child_id, db)
    vs = child.voice_setting
    rate = payload.speaking_rate or (vs.speaking_rate if vs else 0.92)
    pitch = vs.pitch if vs else 1.05
    tts_override = vs.tts_provider if vs else None

    synth = voice_engine.synthesize(
        text=payload.text,
        language=payload.language,
        speaking_rate=rate,
        pitch=pitch,
        provider_override=tts_override,
    )
    return {
        "audio_base64": synth.audio_base64,
        "mime_type": synth.mime_type,
        "provider": synth.provider,
        "bcp47_locale": synth.bcp47_locale,
        "speaking_rate": synth.speaking_rate,
        "pitch": synth.pitch,
        "use_browser_tts": synth.use_browser_tts,
        "captions": synth.captions,
    }


@router.post("/voice/conversation")
async def voice_conversation(
    child_id: str = Form(...),
    module_slug: str = Form(default="ai-conversation-buddy"),
    language_hint: str = Form(default="en-IN"),
    transcript_fallback: Optional[str] = Form(default=None),
    session_id: Optional[str] = Form(default=None),
    audio: Optional[UploadFile] = File(default=None),
    actor: AuthActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    """
    Full 14-step multilingual voicebot pipeline:
    In-memory audio -> STT (or browser speech transcript fallback) -> Language Detection ->
    Safety Check -> Child Profile & Controls -> AI Orchestrator -> Output Safety -> TTS -> Captions -> Progress.
    """
    child = assert_child_access(actor, child_id, db)
    if child.controls and not child.controls.allow_microphone and audio is not None:
        raise HTTPException(status_code=403, detail="Microphone is disabled in Parent Controls.")

    lang_cfg = db.query(LanguageSetting).filter(LanguageSetting.parent_id == child.parent_id).first()
    regional_code = lang_cfg.regional_language_code if lang_cfg else "pa"

    transcript = (transcript_fallback or "").strip()
    stt_provider = "browser_webspeech"
    stt_warning = None

    if audio is not None and not transcript:
        audio_bytes = await audio.read()
        stt_res = voice_engine.transcribe(
            audio_bytes=audio_bytes,
            filename=audio.filename or "recording.webm",
            language_hint=language_hint,
            provider_override=child.voice_setting.stt_provider if child.voice_setting else None,
            configured_regional_code=regional_code,
        )
        transcript = stt_res.text
        stt_provider = stt_res.provider
        stt_warning = stt_res.warning

    if not transcript:
        return {
            "transcript": "",
            "stt_provider": stt_provider,
            "stt_warning": stt_warning or "I could not hear clearly. Please hold the mic button and try again, or type your message!",
            "chat": None,
            "speech": None,
            "raw_audio_stored": False,
        }

    chat_res = _process_child_turn(
        db=db,
        child=child,
        message=transcript,
        module_slug=module_slug,
        requested_language=language_hint,
        session_id=session_id,
        lesson_context=None,
    )

    vs = child.voice_setting
    synth = voice_engine.synthesize(
        text=chat_res.reply_text,
        language=chat_res.reply_language,
        speaking_rate=vs.speaking_rate if vs else 0.92,
        pitch=vs.pitch if vs else 1.05,
        provider_override=vs.tts_provider if vs else None,
    )

    return {
        "transcript": transcript,
        "stt_provider": stt_provider,
        "stt_warning": stt_warning,
        "chat": chat_res.model_dump(),
        "speech": {
            "audio_base64": synth.audio_base64,
            "mime_type": synth.mime_type,
            "provider": synth.provider,
            "bcp47_locale": synth.bcp47_locale,
            "speaking_rate": synth.speaking_rate,
            "pitch": synth.pitch,
            "use_browser_tts": synth.use_browser_tts,
            "captions": synth.captions,
        },
        "raw_audio_stored": False,
    }
