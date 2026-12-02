from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# 1. parents
class Parent(Base):
    __tablename__ = "parents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    pin_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    consent_accepted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    consent_accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    children = relationship("Child", back_populates="parent", cascade="all, delete-orphan")
    language_setting = relationship("LanguageSetting", back_populates="parent", uselist=False, cascade="all, delete-orphan")


# 2. children
class Child(Base):
    __tablename__ = "children"
    __table_args__ = (
        Index("ix_children_parent_id", "parent_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    parent_id: Mapped[str] = mapped_column(String(36), ForeignKey("parents.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    profile_title: Mapped[str] = mapped_column(String(80), nullable=False)  # Little Explorer | Super Explorer
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    age_group: Mapped[str] = mapped_column(String(32), nullable=False)  # little_explorer | super_explorer
    mascot: Mapped[str] = mapped_column(String(32), nullable=False)  # blue_robot | orange_robot
    avatar_color: Mapped[str] = mapped_column(String(32), default="#3B82F6", nullable=False)
    device_label: Mapped[str] = mapped_column(String(100), default="Samsung Galaxy Tab A9", nullable=False)
    learning_level: Mapped[str] = mapped_column(String(32), default="starter", nullable=False)
    stars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    parent = relationship("Parent", back_populates="children")
    settings = relationship("ChildSetting", back_populates="child", uselist=False, cascade="all, delete-orphan")
    controls = relationship("ParentControl", back_populates="child", uselist=False, cascade="all, delete-orphan")
    voice_setting = relationship("VoiceSetting", back_populates="child", uselist=False, cascade="all, delete-orphan")


# 3. child_settings
class ChildSetting(Base):
    __tablename__ = "child_settings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    preferred_language: Mapped[str] = mapped_column(String(16), default="en-IN", nullable=False)
    secondary_language: Mapped[str] = mapped_column(String(16), default="hi", nullable=False)
    subtitles_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    auto_read_aloud: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    hint_first_mode: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sound_effects_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    difficulty_level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)  # 1..5 adaptive
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    child = relationship("Child", back_populates="settings")


# 4. learning_modules
class LearningModule(Base):
    __tablename__ = "learning_modules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    short_title: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    icon: Mapped[str] = mapped_column(String(32), nullable=False)
    color_theme: Mapped[str] = mapped_column(String(32), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_core_module: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    min_age: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    max_age: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 5. lessons
class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (
        Index("ix_lessons_module_age", "module_id", "age_group"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    module_id: Mapped[str] = mapped_column(String(36), ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False)
    age_group: Mapped[str] = mapped_column(String(32), nullable=False)  # little_explorer | super_explorer | all
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en-IN", nullable=False)
    content_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    difficulty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    is_offline_cached: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 6. learning_sessions
class LearningSession(Base):
    __tablename__ = "learning_sessions"
    __table_args__ = (
        Index("ix_sessions_child_started", "child_id", "started_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    module_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("learning_modules.id", ondelete="SET NULL"), nullable=True)
    device_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    language: Mapped[str] = mapped_column(String(16), default="en-IN", nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)  # active | completed | paused
    summary_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


# 7. conversations
class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        Index("ix_conversations_child_session", "child_id", "session_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    session_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("learning_sessions.id", ondelete="SET NULL"), nullable=True)
    module_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("learning_modules.id", ondelete="SET NULL"), nullable=True)
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # child | assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en-IN", nullable=False)
    intent: Mapped[str] = mapped_column(String(32), default="learning", nullable=False)
    provider_mode: Mapped[str] = mapped_column(String(16), default="mock", nullable=False)  # openai | mock
    safety_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 8. learning_activities
class LearningActivity(Base):
    __tablename__ = "learning_activities"
    __table_args__ = (
        Index("ix_activities_child_created", "child_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    session_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("learning_sessions.id", ondelete="SET NULL"), nullable=True)
    module_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("learning_modules.id", ondelete="SET NULL"), nullable=True)
    activity_type: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    effort_stars: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 9. quiz_questions
class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    __table_args__ = (
        Index("ix_quiz_questions_module_age", "module_id", "age_group"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    module_id: Mapped[str] = mapped_column(String(36), ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False)
    age_group: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    correct_answer: Mapped[str] = mapped_column(String(200), nullable=False)
    hint_text: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_text: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en-IN", nullable=False)
    difficulty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 10. quiz_attempts
class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    __table_args__ = (
        Index("ix_quiz_attempts_child_created", "child_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    question_id: Mapped[str] = mapped_column(String(36), ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False)
    module_id: Mapped[str] = mapped_column(String(36), ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False)
    selected_answer: Mapped[str] = mapped_column(String(200), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    hints_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    time_taken_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 11. learning_progress
class LearningProgress(Base):
    __tablename__ = "learning_progress"
    __table_args__ = (
        UniqueConstraint("child_id", "module_id", name="uq_progress_child_module"),
        Index("ix_progress_child", "child_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    module_id: Mapped[str] = mapped_column(String(36), ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False)
    lessons_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    activities_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quizzes_taken: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quizzes_correct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_minutes: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    mastery_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 0..100
    last_activity_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)


# 12. vocabulary_progress
class VocabularyProgress(Base):
    __tablename__ = "vocabulary_progress"
    __table_args__ = (
        UniqueConstraint("child_id", "word", "language", name="uq_vocab_child_word_lang"),
        Index("ix_vocab_child", "child_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    word: Mapped[str] = mapped_column(String(80), nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en-IN", nullable=False)
    meaning: Mapped[str] = mapped_column(Text, nullable=False)
    example_sentence: Mapped[str] = mapped_column(Text, default="", nullable=False)
    mastery_level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)  # 1..5
    practice_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    last_practiced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 13. achievements
class Achievement(Base):
    __tablename__ = "achievements"
    __table_args__ = (
        UniqueConstraint("child_id", "badge_code", name="uq_achievement_child_badge"),
        Index("ix_achievements_child", "child_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    badge_code: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    icon: Mapped[str] = mapped_column(String(32), default="star", nullable=False)
    stars_awarded: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    earned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 14. parent_controls
class ParentControl(Base):
    __tablename__ = "parent_controls"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    daily_limit_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    suggested_session_minutes: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    enabled_modules_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    module_limits_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_paused: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pause_reason: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    strict_safety_mode: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    data_retention_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    allow_microphone: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    quiet_hours_start: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)  # e.g. "21:00"
    quiet_hours_end: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)    # e.g. "07:00"
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    child = relationship("Child", back_populates="controls")


# 15. safety_events
class SafetyEvent(Base):
    __tablename__ = "safety_events"
    __table_args__ = (
        Index("ix_safety_events_child_created", "child_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)  # low | medium | high | critical
    category: Mapped[str] = mapped_column(String(64), nullable=False)  # distress | pii_attempt | unsafe_topic | moderation
    trigger_summary: Mapped[str] = mapped_column(Text, nullable=False)
    action_taken: Mapped[str] = mapped_column(String(120), nullable=False)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 16. language_settings
class LanguageSetting(Base):
    __tablename__ = "language_settings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    parent_id: Mapped[str] = mapped_column(String(36), ForeignKey("parents.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    primary_language: Mapped[str] = mapped_column(String(16), default="en-IN", nullable=False)
    secondary_language: Mapped[str] = mapped_column(String(16), default="hi", nullable=False)
    regional_language_code: Mapped[str] = mapped_column(String(16), default="pa", nullable=False)
    regional_language_name: Mapped[str] = mapped_column(String(64), default="Punjabi (Demo)", nullable=False)
    allow_language_switching: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    parent = relationship("Parent", back_populates="language_setting")


# 17. voice_settings
class VoiceSetting(Base):
    __tablename__ = "voice_settings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    child_id: Mapped[str] = mapped_column(String(36), ForeignKey("children.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    stt_provider: Mapped[str] = mapped_column(String(32), default="auto", nullable=False)
    tts_provider: Mapped[str] = mapped_column(String(32), default="auto", nullable=False)
    voice_name_en: Mapped[str] = mapped_column(String(64), default="en-IN-friendly", nullable=False)
    voice_name_hi: Mapped[str] = mapped_column(String(64), default="hi-IN-warm", nullable=False)
    voice_name_regional: Mapped[str] = mapped_column(String(64), default="regional-warm", nullable=False)
    speaking_rate: Mapped[float] = mapped_column(Float, default=0.92, nullable=False)  # Clear, child-friendly pace
    pitch: Mapped[float] = mapped_column(Float, default=1.05, nullable=False)
    push_to_talk_only: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    store_raw_audio: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    child = relationship("Child", back_populates="voice_setting")
