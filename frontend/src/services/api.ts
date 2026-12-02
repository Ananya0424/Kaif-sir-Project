import type {
  AIChatReply,
  AIStatusResponse,
  ChildProfile,
  ChildSettings,
  LanguageConfigResponse,
  LearningModuleItem,
  LessonItem,
  QuizQuestionItem,
  SpeechSynthesisMeta,
} from "../types";

const API_BASE = "";

const STORAGE_KEYS = {
  CHILD_TOKEN: "zakak_child_token",
  CHILD_PROFILE: "zakak_child_profile",
  PARENT_TOKEN: "zakak_parent_token",
  DEVICE_ID: "zakak_device_id",
  OFFLINE_PACK_PREFIX: "zakak_offline_pack_",
  OFFLINE_QUEUE_PREFIX: "zakak_offline_queue_",
};

export function getOrCreateDeviceId(): string {
  let id = localStorage.getItem(STORAGE_KEYS.DEVICE_ID);
  if (!id) {
    id = `tab-a9-${Math.random().toString(36).slice(2, 10)}`;
    localStorage.setItem(STORAGE_KEYS.DEVICE_ID, id);
  }
  return id;
}

export function getChildToken(): string | null {
  return localStorage.getItem(STORAGE_KEYS.CHILD_TOKEN);
}

export function setChildSession(token: string, profile: ChildProfile): void {
  localStorage.setItem(STORAGE_KEYS.CHILD_TOKEN, token);
  localStorage.setItem(STORAGE_KEYS.CHILD_PROFILE, JSON.stringify(profile));
}

export function getSavedChildProfile(): ChildProfile | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.CHILD_PROFILE);
    return raw ? (JSON.parse(raw) as ChildProfile) : null;
  } catch {
    return null;
  }
}

export function clearChildSession(): void {
  localStorage.removeItem(STORAGE_KEYS.CHILD_TOKEN);
  localStorage.removeItem(STORAGE_KEYS.CHILD_PROFILE);
}

export function getParentToken(): string | null {
  return localStorage.getItem(STORAGE_KEYS.PARENT_TOKEN);
}

export function setParentToken(token: string): void {
  localStorage.setItem(STORAGE_KEYS.PARENT_TOKEN, token);
}

export function clearParentToken(): void {
  localStorage.removeItem(STORAGE_KEYS.PARENT_TOKEN);
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  authRole: "child" | "parent" | "none" = "child"
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (authRole === "child") {
    const t = getChildToken();
    if (t) headers.set("Authorization", `Bearer ${t}`);
  } else if (authRole === "parent") {
    const t = getParentToken();
    if (t) headers.set("Authorization", `Bearer ${t}`);
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const text = await res.text();
  let data: any = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data as T;
}

export const api = {
  getAIStatus: () => request<AIStatusResponse>("/api/ai/status", {}, "none"),

  getProfilesPreview: () =>
    request<{ profiles: ChildProfile[] }>("/api/auth/profiles-preview", {}, "none"),

  startChildSession: (child_id: string) =>
    request<{ access_token: string; child_id: string; parent_id: string }>(
      "/api/auth/child-session",
      {
        method: "POST",
        body: JSON.stringify({ child_id, device_id: getOrCreateDeviceId() }),
      },
      "none"
    ),

  parentLogin: (email: string, password: string) =>
    request<{ access_token: string; parent_id: string }>(
      "/api/auth/login",
      { method: "POST", body: JSON.stringify({ email, password }) },
      "none"
    ),

  parentRegister: (email: string, full_name: string, password: string, pin: string) =>
    request<{ access_token: string; parent_id: string }>(
      "/api/auth/register",
      {
        method: "POST",
        body: JSON.stringify({ email, full_name, password, pin, consent_accepted: true }),
      },
      "none"
    ),

  getChild: (childId: string) => request<ChildProfile>(`/api/children/${childId}`, {}, "child"),

  getChildSettings: (childId: string) =>
    request<ChildSettings>(`/api/children/${childId}/settings`, {}, "child"),

  updateChildSettings: (childId: string, body: Partial<ChildSettings>) =>
    request<ChildSettings>(
      `/api/children/${childId}/settings`,
      { method: "PATCH", body: JSON.stringify(body) },
      "child"
    ),

  getChildAchievements: (childId: string) =>
    request<{ child_id: string; total_stars: number; achievements: any[] }>(
      `/api/children/${childId}/achievements`,
      {},
      "child"
    ),

  getModules: (childId: string) =>
    request<{ modules: LearningModuleItem[] }>(`/api/modules?child_id=${childId}`, {}, "child"),

  getLessons: (moduleSlug: string, ageGroup?: string) =>
    request<{ lessons: LessonItem[] }>(
      `/api/lessons?module_slug=${encodeURIComponent(moduleSlug)}${ageGroup ? `&age_group=${ageGroup}` : ""}`,
      {},
      "child"
    ),

  getQuizzes: (childId: string, moduleSlug: string, limit = 5) =>
    request<{ questions: QuizQuestionItem[] }>(
      `/api/quizzes/${childId}?module_slug=${encodeURIComponent(moduleSlug)}&limit=${limit}`,
      {},
      "child"
    ),

  submitQuiz: (payload: {
    child_id: string;
    question_id: string;
    selected_answer: string;
    hints_used: number;
    time_taken_seconds: number;
  }) =>
    request<{
      is_correct: boolean;
      correct_answer: string | null;
      hint_text: string;
      explanation_text: string | null;
      encouragement: string;
      stars_awarded: number;
      total_stars: number;
      new_badge: any;
    }>("/api/quizzes/submit", { method: "POST", body: JSON.stringify(payload) }, "child"),

  startLearningSession: (child_id: string, module_slug: string, language: string) =>
    request<{ session_id: string; suggested_session_minutes: number }>(
      "/api/learning/start",
      {
        method: "POST",
        body: JSON.stringify({ child_id, module_slug, device_id: getOrCreateDeviceId(), language }),
      },
      "child"
    ),

  completeLearningSession: (session_id: string, duration_seconds: number, stars_earned = 2, lesson_completed = false) =>
    request<{ status: string; total_stars: number }>(
      "/api/learning/complete",
      {
        method: "POST",
        body: JSON.stringify({ session_id, duration_seconds, stars_earned, lesson_completed }),
      },
      "child"
    ),

  logActivity: (payload: {
    child_id: string;
    module_slug: string;
    activity_type: string;
    title: string;
    effort_stars?: number;
    metadata?: Record<string, any>;
  }) =>
    request<{ activity_id: string; stars_awarded: number; total_stars: number; new_badge: any }>(
      "/api/learning/activity",
      { method: "POST", body: JSON.stringify(payload) },
      "child"
    ),

  getDailyChallenge: (childId: string) =>
    request<{ child_id: string; title: string; no_pressure_note: string; tasks: any[] }>(
      `/api/learning/daily-challenge/${childId}`,
      {},
      "child"
    ),

  getVocabulary: (childId: string) =>
    request<{ words: any[] }>(`/api/progress/${childId}/vocabulary`, {}, "child"),

  addVocabulary: (childId: string, word: string, meaning: string, example_sentence: string, language = "en-IN") =>
    request<{ word: string; mastery_level: number; stars_awarded: number; new_badge: any }>(
      `/api/progress/${childId}/vocabulary`,
      { method: "POST", body: JSON.stringify({ word, meaning, example_sentence, language }) },
      "child"
    ),

  getLanguages: (role: "child" | "parent" = "child") =>
    request<LanguageConfigResponse>("/api/settings/languages", {}, role),

  aiChat: (payload: {
    child_id: string;
    message: string;
    module_slug: string;
    language?: string;
    session_id?: string | null;
    lesson_context?: string;
  }) =>
    request<AIChatReply>("/api/ai/chat", { method: "POST", body: JSON.stringify(payload) }, "child"),

  voiceSpeak: (child_id: string, text: string, language: string) =>
    request<SpeechSynthesisMeta>(
      "/api/ai/voice/speak",
      { method: "POST", body: JSON.stringify({ child_id, text, language }) },
      "child"
    ),

  voiceConversation: (formData: FormData) =>
    request<{
      transcript: string;
      stt_provider: string;
      stt_warning: string | null;
      chat: AIChatReply | null;
      speech: SpeechSynthesisMeta | null;
      raw_audio_stored: boolean;
    }>("/api/ai/voice/conversation", { method: "POST", body: formData }, "child"),

  // Offline support helpers (caches safe educational packs only, never private chats)
  downloadOfflinePack: async (childId: string) => {
    const pack = await request<any>(`/api/learning/offline-pack/${childId}`, {}, "child");
    localStorage.setItem(`${STORAGE_KEYS.OFFLINE_PACK_PREFIX}${childId}`, JSON.stringify(pack));
    return pack;
  },

  getCachedOfflinePack: (childId: string) => {
    try {
      const raw = localStorage.getItem(`${STORAGE_KEYS.OFFLINE_PACK_PREFIX}${childId}`);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },

  queueOfflineProgress: (childId: string, item: { module_slug: string; activity_type: string; title: string; effort_stars: number; duration_seconds: number }) => {
    const key = `${STORAGE_KEYS.OFFLINE_QUEUE_PREFIX}${childId}`;
    const current = JSON.parse(localStorage.getItem(key) || "[]");
    current.push({ ...item, completed_at: new Date().toISOString() });
    localStorage.setItem(key, JSON.stringify(current));
  },

  syncOfflineQueue: async (childId: string) => {
    const key = `${STORAGE_KEYS.OFFLINE_QUEUE_PREFIX}${childId}`;
    const items = JSON.parse(localStorage.getItem(key) || "[]");
    if (!items.length) return { synced_items: 0 };
    const res = await request<{ synced_items: number; total_stars: number }>(
      "/api/learning/offline-sync",
      { method: "POST", body: JSON.stringify({ child_id: childId, items }) },
      "child"
    );
    localStorage.removeItem(key);
    return res;
  },

  // --- Parent Command Centre APIs ---
  getParentDashboard: () => request<any>("/api/parent/dashboard", {}, "parent"),

  getWeeklyProgress: (childId: string) => request<any>(`/api/progress/${childId}/weekly`, {}, "parent"),

  getMonthlyProgress: (childId: string) => request<any>(`/api/progress/${childId}/monthly`, {}, "parent"),

  createChild: (payload: { name: string; age: number; mascot: string; device_label: string; learning_level: string }) =>
    request<ChildProfile>("/api/children", { method: "POST", body: JSON.stringify(payload) }, "parent"),

  updateChild: (childId: string, payload: Record<string, any>) =>
    request<ChildProfile>(`/api/children/${childId}`, { method: "PATCH", body: JSON.stringify(payload) }, "parent"),

  updateParentControls: (payload: Record<string, any>) =>
    request<any>("/api/parent/controls", { method: "PATCH", body: JSON.stringify(payload) }, "parent"),

  updateLanguageSettings: (payload: Record<string, any>) =>
    request<any>("/api/settings/language", { method: "PATCH", body: JSON.stringify(payload) }, "parent"),

  getVoiceSettings: (childId: string) => request<any>(`/api/settings/voice/${childId}`, {}, "parent"),

  updateVoiceSettings: (payload: Record<string, any>) =>
    request<any>("/api/settings/voice", { method: "PATCH", body: JSON.stringify(payload) }, "parent"),

  acknowledgeSafetyEvent: (eventId: string) =>
    request<any>(`/api/parent/safety-events/${eventId}/acknowledge`, { method: "POST" }, "parent"),

  exportChildData: (childId: string) => request<any>(`/api/parent/export/${childId}`, {}, "parent"),

  deleteChildData: (childId: string, scope: "conversations" | "all_history") =>
    request<any>(`/api/parent/data/${childId}?scope=${scope}`, { method: "DELETE" }, "parent"),

  runRetentionCleanup: () => request<any>("/api/parent/retention-cleanup", { method: "POST" }, "parent"),

  updateConsent: (consent_accepted: boolean) =>
    request<any>("/api/parent/consent", { method: "POST", body: JSON.stringify({ consent_accepted }) }, "parent"),
};
