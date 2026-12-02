# ZAK & AK AI Buddy — System Architecture

## 1. High-Level Architecture

```
+-------------------------------------------------------------------+
|             Samsung Galaxy Tab A9 #1 (Little Explorer, 5y)        |
|             Samsung Galaxy Tab A9 #2 (Super Explorer, 7y)         |
|             Parent Web Browser (Desktop / Mobile / Tablet)        |
|                                                                   |
|  React 18 + TypeScript + Vite + Tailwind CSS + PWA Service Worker |
|  - Independent Device Child Sessions (Bearer Child Token)         |
|  - Push-to-Talk Audio Capture + Web Audio / TTS Playback          |
|  - Offline Content Cache & Progress Sync Queue (localStorage/SW)  |
+---------------------------------+---------------------------------+
                                  | HTTPS / REST JSON + Multipart Audio
                                  v
+-------------------------------------------------------------------+
|                   FastAPI Backend (Python 3.11)                   |
|                                                                   |
|  [Auth & Isolation Middleware]  [Rate Limiter]  [CORS & Headers]  |
|                                                                   |
|  +-----------------------+    +--------------------------------+  |
|  | Child Safety Engine   |    | Central AI Orchestration       |  |
|  | - Pre-input rules     |<-->| - Child Profile & Age (5 vs 7) |  |
|  | - PII redaction/block |    | - Intent Classification        |  |
|  | - Distress protocol   |    | - Module Pedagogical Prompts   |  |
|  | - OpenAI Moderation   |    | - Session Context Window       |  |
|  | - Post-output filter  |    | - OpenAI / Transparent Mock    |  |
|  +-----------------------+    +--------------------------------+  |
|                                                                   |
|  +-------------------------------------------------------------+  |
|  | Modular Voicebot Engine (Provider-Independent Interfaces)   |  |
|  | - SpeechRecognitionProvider (OpenAI Whisper | Mock)         |  |
|  | - LanguageDetectionProvider (Script/Lexicon | OpenAI)       |  |
|  | - AIResponseProvider (OpenAI Chat | Educational Mock)       |  |
|  | - TextToSpeechProvider (OpenAI TTS | Browser WebSpeech)     |  |
|  | - SafetyProvider (Rule Engine + OpenAI Moderation)          |  |
|  +-------------------------------------------------------------+  |
+---------------------------------+---------------------------------+
                                  | SQLAlchemy 2.0 + Alembic
                                  v
+-------------------------------------------------------------------+
|        PostgreSQL (Production / Supabase) / SQLite (Local)        |
|  17 Relational Tables with strict child_id isolation & indexes    |
+-------------------------------------------------------------------+
```

## 2. Database Entity Relationship Diagram (17 Core Tables)

```mermaid
erDiagram
    parents ||--o{ children : manages
    parents ||--o{ language_settings : configures
    children ||--|| child_settings : has
    children ||--|| parent_controls : governed_by
    children ||--|| voice_settings : prefers
    children ||--o{ learning_sessions : attends
    children ||--o{ conversations : participates
    children ||--o{ learning_activities : completes
    children ||--o{ quiz_attempts : takes
    children ||--o{ learning_progress : tracks
    children ||--o{ vocabulary_progress : learns
    children ||--o{ achievements : earns
    children ||--o{ safety_events : triggers
    learning_modules ||--o{ lessons : contains
    learning_modules ||--o{ quiz_questions : has
    learning_modules ||--o{ learning_sessions : hosts
    learning_modules ||--o{ learning_progress : aggregates
    learning_sessions ||--o{ conversations : groups
    learning_sessions ||--o{ learning_activities : records
    quiz_questions ||--o{ quiz_attempts : answered_in
```

## 3. Data Isolation & Security Design
1. **Strict Child Isolation**: Every child device authenticates into an isolated child session token scoped exclusively to a single `child_id` and `device_id`. Child tokens can NEVER access `/api/parent/*` endpoints or another child's `child_id`.
2. **Parent Command Centre Protection**: Protected by email + bcrypt password authentication (JWT with `role="parent"`) plus optional PIN verification for quick handoff from a tablet.
3. **Zero Raw Audio Persistence**: Audio uploaded to `/api/ai/voice/*` is processed strictly in-memory and discarded immediately (`STORE_RAW_AUDIO=false`).
4. **No PII Collection**: Safety rules detect and block/warn against sharing phone numbers, home addresses, school names, or passwords.
5. **Sensitive Distress Protocol**: If a child expresses danger, abuse, injury, bullying, or severe fear, the backend responds calmly without interrogation, never promises secrecy, encourages talking to a trusted parent/adult, flags a `show_parent_help=true` UI card, and creates a high-priority `safety_events` record for the Parent Command Centre.
6. **Configurable Regional Indian Language**: Never hardcoded. Stored in `language_settings` and selected from an extensible catalog (Punjabi default demo, plus Tamil, Telugu, Marathi, Bengali, Gujarati, Kannada, Malayalam, Urdu, Odia, Assamese).
