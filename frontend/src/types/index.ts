export interface ChildProfile {
  id: string;
  name: string;
  profile_title: string;
  age: number;
  age_group: "little_explorer" | "super_explorer";
  mascot: "blue_robot" | "orange_robot";
  avatar_color: string;
  device_label: string;
  learning_level?: string;
  stars: number;
  is_active?: boolean;
  preferred_language?: string;
  is_paused?: boolean;
  daily_limit_minutes?: number;
  suggested_session_minutes?: number;
}

export interface ChildSettings {
  child_id: string;
  preferred_language: string;
  secondary_language: string;
  subtitles_enabled: boolean;
  auto_read_aloud: boolean;
  hint_first_mode: boolean;
  sound_effects_enabled: boolean;
  difficulty_level: number;
}

export interface LearningModuleItem {
  id: string;
  slug: string;
  name: string;
  short_title: string;
  description: string;
  icon: string;
  color_theme: string;
  display_order: number;
  enabled: boolean;
}

export interface LessonItem {
  id: string;
  module_id?: string;
  module_slug?: string;
  age_group?: string;
  title: string;
  summary: string;
  language?: string;
  content: Record<string, any>;
  difficulty?: number;
  estimated_minutes?: number;
}

export interface QuizQuestionItem {
  id: string;
  module_slug?: string;
  category: string;
  question_text: string;
  options: string[];
  correct_answer?: string;
  hint_text: string;
  explanation_text?: string;
  difficulty?: number;
}

export interface AIChatReply {
  reply_text: string;
  captions: string;
  detected_language: string;
  reply_language: string;
  intent: string;
  module_slug: string;
  provider_mode: string;
  safety_status: "safe" | "redirected" | "distress" | "pii_warning";
  show_parent_help: boolean;
  follow_up_prompts: string[];
  grammar_tip?: string | null;
  hint?: string | null;
  stars_awarded: number;
  new_badge?: AchievementBadge | null;
  session_id?: string | null;
  usage_warning?: string | null;
}

export interface SpeechSynthesisMeta {
  audio_base64: string | null;
  mime_type: string;
  provider: string;
  bcp47_locale: string;
  speaking_rate: number;
  pitch: number;
  use_browser_tts: boolean;
  captions: string;
}

export interface AchievementBadge {
  id?: string;
  badge_code: string;
  title: string;
  description?: string;
  icon: string;
  stars_awarded: number;
  earned_at?: string;
}

export interface ActiveLanguageOption {
  code: string;
  name: string;
  native_name: string;
  bcp47: string;
  category: string;
}

export interface LanguageConfigResponse {
  active_configuration: {
    primary_language: string;
    secondary_language: string;
    regional_language_code: string;
    regional_language_name: string;
    regional_native_name: string;
    is_demo_default: boolean;
    allow_language_switching: boolean;
  };
  active_languages: ActiveLanguageOption[];
  regional_catalog: Array<{
    code: string;
    name: string;
    native_name: string;
    bcp47: string;
    demo_default: boolean;
  }>;
}

export interface AIStatusResponse {
  ai_mode: string;
  openai_configured: boolean;
  chat_model: string;
  stt_provider: string;
  tts_provider: string;
  store_raw_audio: boolean;
  notice: string;
}
