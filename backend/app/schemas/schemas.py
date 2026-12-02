from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# --- Auth ---
class ParentRegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    pin: Optional[str] = Field(default="2468", min_length=4, max_length=8)
    consent_accepted: bool = True


class ParentLoginRequest(BaseModel):
    email: str
    password: str


class PinVerifyRequest(BaseModel):
    pin: str = Field(..., min_length=4, max_length=8)


class ChildSessionRequest(BaseModel):
    child_id: str
    device_id: str = Field(default="galaxy-tab-a9", max_length=100)


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    parent_id: str
    child_id: Optional[str] = None
    expires_in_minutes: int


# --- Children ---
class ChildCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    age: int = Field(..., ge=3, le=12)
    profile_title: Optional[str] = None
    mascot: Optional[str] = None  # blue_robot | orange_robot
    device_label: str = "Samsung Galaxy Tab A9"
    learning_level: str = "starter"
    preferred_language: str = "en-IN"


class ChildUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    age: Optional[int] = Field(default=None, ge=3, le=12)
    profile_title: Optional[str] = None
    mascot: Optional[str] = None
    device_label: Optional[str] = None
    learning_level: Optional[str] = None
    is_active: Optional[bool] = None


class ChildSettingsUpdateRequest(BaseModel):
    preferred_language: Optional[str] = None
    secondary_language: Optional[str] = None
    subtitles_enabled: Optional[bool] = None
    auto_read_aloud: Optional[bool] = None
    hint_first_mode: Optional[bool] = None
    sound_effects_enabled: Optional[bool] = None
    difficulty_level: Optional[int] = Field(default=None, ge=1, le=5)


class ChildSummary(BaseModel):
    id: str
    name: str
    profile_title: str
    age: int
    age_group: str
    mascot: str
    avatar_color: str
    device_label: str
    learning_level: str
    stars: int
    is_active: bool
    preferred_language: str = "en-IN"
    is_paused: bool = False
    daily_limit_minutes: int = 30
    suggested_session_minutes: int = 10


# --- Learning ---
class LearningStartRequest(BaseModel):
    child_id: str
    module_slug: str
    device_id: str = "galaxy-tab-a9"
    language: str = "en-IN"


class LearningCompleteRequest(BaseModel):
    session_id: str
    duration_seconds: int = Field(default=60, ge=0, le=7200)
    summary_note: Optional[str] = None
    stars_earned: int = Field(default=2, ge=0, le=20)
    lesson_completed: bool = False


class ActivityLogRequest(BaseModel):
    child_id: str
    module_slug: str
    activity_type: str
    title: str
    effort_stars: int = Field(default=2, ge=0, le=15)
    session_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class QuizSubmitRequest(BaseModel):
    child_id: str
    question_id: str
    selected_answer: str
    hints_used: int = Field(default=0, ge=0, le=5)
    time_taken_seconds: int = Field(default=10, ge=0, le=600)


class OfflineSyncItem(BaseModel):
    module_slug: str
    activity_type: str
    title: str
    effort_stars: int = 1
    duration_seconds: int = 60
    completed_at: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class OfflineSyncRequest(BaseModel):
    child_id: str
    items: List[OfflineSyncItem]


# --- AI & Voice ---
class AIChatRequest(BaseModel):
    child_id: str
    message: str = Field(..., min_length=1, max_length=1200)
    module_slug: str = "ai-conversation-buddy"
    language: Optional[str] = None
    session_id: Optional[str] = None
    lesson_context: Optional[str] = None


class AIChatResponse(BaseModel):
    reply_text: str
    captions: str
    detected_language: str
    reply_language: str
    intent: str
    module_slug: str
    provider_mode: str  # openai | mock
    safety_status: str  # safe | redirected | distress | pii_warning
    show_parent_help: bool = False
    follow_up_prompts: List[str] = Field(default_factory=list)
    grammar_tip: Optional[str] = None
    hint: Optional[str] = None
    stars_awarded: int = 0
    new_badge: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = None
    usage_warning: Optional[str] = None


class VoiceSpeakRequest(BaseModel):
    child_id: str
    text: str = Field(..., min_length=1, max_length=1500)
    language: str = "en-IN"
    speaking_rate: Optional[float] = Field(default=None, ge=0.6, le=1.3)


class VocabularyCreateRequest(BaseModel):
    word: str = Field(..., min_length=1, max_length=80)
    language: str = "en-IN"
    meaning: str = Field(..., min_length=1, max_length=400)
    example_sentence: str = ""


# --- Parent Controls & Settings ---
class ParentControlsUpdateRequest(BaseModel):
    child_id: str
    daily_limit_minutes: Optional[int] = Field(default=None, ge=5, le=180)
    suggested_session_minutes: Optional[int] = Field(default=None, ge=3, le=60)
    enabled_modules: Optional[List[str]] = None
    module_limits: Optional[Dict[str, int]] = None
    is_paused: Optional[bool] = None
    pause_reason: Optional[str] = None
    strict_safety_mode: Optional[bool] = None
    data_retention_days: Optional[int] = Field(default=None, ge=1, le=365)
    allow_microphone: Optional[bool] = None
    quiet_hours_start: Optional[str] = None
    quiet_hours_end: Optional[str] = None


class LanguageSettingsUpdateRequest(BaseModel):
    primary_language: Optional[str] = None
    secondary_language: Optional[str] = None
    regional_language_code: Optional[str] = None
    allow_language_switching: Optional[bool] = None


class VoiceSettingsUpdateRequest(BaseModel):
    child_id: str
    stt_provider: Optional[str] = None
    tts_provider: Optional[str] = None
    voice_name_en: Optional[str] = None
    voice_name_hi: Optional[str] = None
    voice_name_regional: Optional[str] = None
    speaking_rate: Optional[float] = Field(default=None, ge=0.6, le=1.3)
    pitch: Optional[float] = Field(default=None, ge=0.7, le=1.3)
    push_to_talk_only: Optional[bool] = None
    store_raw_audio: Optional[bool] = None


class ConsentUpdateRequest(BaseModel):
    consent_accepted: bool
