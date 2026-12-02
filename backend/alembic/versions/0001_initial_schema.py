"""Initial schema for ZAK & AK AI Buddy (all 17 core relational tables).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-30
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "parents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("pin_hash", sa.String(255), nullable=True),
        sa.Column("consent_accepted", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("consent_accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_parents_email", "parents", ["email"], unique=True)

    op.create_table(
        "children",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("parent_id", sa.String(36), sa.ForeignKey("parents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("profile_title", sa.String(80), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("age_group", sa.String(32), nullable=False),
        sa.Column("mascot", sa.String(32), nullable=False),
        sa.Column("avatar_color", sa.String(32), nullable=False),
        sa.Column("device_label", sa.String(100), nullable=False),
        sa.Column("learning_level", sa.String(32), nullable=False),
        sa.Column("stars", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_children_parent_id", "children", ["parent_id"])

    op.create_table(
        "child_settings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("preferred_language", sa.String(16), nullable=False),
        sa.Column("secondary_language", sa.String(16), nullable=False),
        sa.Column("subtitles_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("auto_read_aloud", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("hint_first_mode", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sound_effects_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("difficulty_level", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "learning_modules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("slug", sa.String(64), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("short_title", sa.String(64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("icon", sa.String(32), nullable=False),
        sa.Column("color_theme", sa.String(32), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("is_core_module", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("min_age", sa.Integer(), nullable=False),
        sa.Column("max_age", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "lessons",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("module_id", sa.String(36), sa.ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("age_group", sa.String(32), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("content_json", sa.JSON(), nullable=False),
        sa.Column("difficulty", sa.Integer(), nullable=False),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False),
        sa.Column("is_offline_cached", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_lessons_module_age", "lessons", ["module_id", "age_group"])

    op.create_table(
        "learning_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False),
        sa.Column("module_id", sa.String(36), sa.ForeignKey("learning_modules.id", ondelete="SET NULL"), nullable=True),
        sa.Column("device_id", sa.String(100), nullable=True),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("summary_note", sa.Text(), nullable=True),
    )
    op.create_index("ix_sessions_child_started", "learning_sessions", ["child_id", "started_at"])

    op.create_table(
        "conversations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("learning_sessions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("module_id", sa.String(36), sa.ForeignKey("learning_modules.id", ondelete="SET NULL"), nullable=True),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("intent", sa.String(32), nullable=False),
        sa.Column("provider_mode", sa.String(16), nullable=False),
        sa.Column("safety_flagged", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_conversations_child_session", "conversations", ["child_id", "session_id", "created_at"])

    op.create_table(
        "learning_activities",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("learning_sessions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("module_id", sa.String(36), sa.ForeignKey("learning_modules.id", ondelete="SET NULL"), nullable=True),
        sa.Column("activity_type", sa.String(48), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("effort_stars", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_activities_child_created", "learning_activities", ["child_id", "created_at"])

    op.create_table(
        "quiz_questions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("module_id", sa.String(36), sa.ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("age_group", sa.String(32), nullable=False),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("options_json", sa.JSON(), nullable=False),
        sa.Column("correct_answer", sa.String(200), nullable=False),
        sa.Column("hint_text", sa.Text(), nullable=False),
        sa.Column("explanation_text", sa.Text(), nullable=False),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("difficulty", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_quiz_questions_module_age", "quiz_questions", ["module_id", "age_group"])

    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.String(36), sa.ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("module_id", sa.String(36), sa.ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("selected_answer", sa.String(200), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("hints_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("time_taken_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_quiz_attempts_child_created", "quiz_attempts", ["child_id", "created_at"])

    op.create_table(
        "learning_progress",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False),
        sa.Column("module_id", sa.String(36), sa.ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lessons_completed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("activities_completed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("quizzes_taken", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("quizzes_correct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_minutes", sa.Float(), nullable=False, server_default="0"),
        sa.Column("mastery_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("child_id", "module_id", name="uq_progress_child_module"),
    )
    op.create_index("ix_progress_child", "learning_progress", ["child_id"])

    op.create_table(
        "vocabulary_progress",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False),
        sa.Column("word", sa.String(80), nullable=False),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("meaning", sa.Text(), nullable=False),
        sa.Column("example_sentence", sa.Text(), nullable=False),
        sa.Column("mastery_level", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("practice_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("last_practiced_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("child_id", "word", "language", name="uq_vocab_child_word_lang"),
    )
    op.create_index("ix_vocab_child", "vocabulary_progress", ["child_id"])

    op.create_table(
        "achievements",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False),
        sa.Column("badge_code", sa.String(64), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("icon", sa.String(32), nullable=False),
        sa.Column("stars_awarded", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("earned_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("child_id", "badge_code", name="uq_achievement_child_badge"),
    )
    op.create_index("ix_achievements_child", "achievements", ["child_id"])

    op.create_table(
        "parent_controls",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("daily_limit_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("suggested_session_minutes", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("enabled_modules_json", sa.JSON(), nullable=False),
        sa.Column("module_limits_json", sa.JSON(), nullable=False),
        sa.Column("is_paused", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("pause_reason", sa.String(200), nullable=True),
        sa.Column("strict_safety_mode", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("data_retention_days", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("allow_microphone", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("quiet_hours_start", sa.String(8), nullable=True),
        sa.Column("quiet_hours_end", sa.String(8), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "safety_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("trigger_summary", sa.Text(), nullable=False),
        sa.Column("action_taken", sa.String(120), nullable=False),
        sa.Column("acknowledged", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_safety_events_child_created", "safety_events", ["child_id", "created_at"])

    op.create_table(
        "language_settings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("parent_id", sa.String(36), sa.ForeignKey("parents.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("primary_language", sa.String(16), nullable=False),
        sa.Column("secondary_language", sa.String(16), nullable=False),
        sa.Column("regional_language_code", sa.String(16), nullable=False),
        sa.Column("regional_language_name", sa.String(64), nullable=False),
        sa.Column("allow_language_switching", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "voice_settings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("children.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("stt_provider", sa.String(32), nullable=False),
        sa.Column("tts_provider", sa.String(32), nullable=False),
        sa.Column("voice_name_en", sa.String(64), nullable=False),
        sa.Column("voice_name_hi", sa.String(64), nullable=False),
        sa.Column("voice_name_regional", sa.String(64), nullable=False),
        sa.Column("speaking_rate", sa.Float(), nullable=False),
        sa.Column("pitch", sa.Float(), nullable=False),
        sa.Column("push_to_talk_only", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("store_raw_audio", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    for tbl in [
        "voice_settings",
        "language_settings",
        "safety_events",
        "parent_controls",
        "achievements",
        "vocabulary_progress",
        "learning_progress",
        "quiz_attempts",
        "quiz_questions",
        "learning_activities",
        "conversations",
        "learning_sessions",
        "lessons",
        "learning_modules",
        "child_settings",
        "children",
        "parents",
    ]:
        op.drop_table(tbl)
