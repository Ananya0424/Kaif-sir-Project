# ZAK & AK AI Buddy (Kids AI Buddy)

**"Think. Speak. Explore. Create. Learn."**

A production-oriented, child-safe, multilingual AI learning, voicebot, and intellectual development platform designed for two children using independent **Samsung Galaxy Tab A9** tablets — **Little Explorer (Age 5, Friendly Blue Robot)** and **Super Explorer (Age 7, Friendly Orange Robot)** — managed centrally by a secure **Parent Command Centre**.

---

## Live Deployment

- **Live App (PWA):** https://kaif-sir-project.vercel.app
- **API Health Check:** https://kaif-sir-project.vercel.app/api/health
- **Interactive API Docs (Swagger):** https://kaif-sir-project.vercel.app/docs

---

## Key Capabilities

- **Two Independent Child Experiences**:
  - **Little Explorer (Age 5, Blue Robot)**: Short explanations, concrete examples, simple vocabulary, picture/audio learning, repetition, 5–10 min gentle sessions.
  - **Super Explorer (Age 7, Orange Robot)**: Logical reasoning, detailed explanations, vocabulary enrichment, mental maths, science exploration, creative problem-solving, 10–15 min sessions.
- **Eight Core Learning Modules + Brain Games + Daily Challenge + Achievements**:
  1. **AI Conversation Buddy** (voice-first multilingual English/Hindi/Regional partner)
  2. **Interactive Story World** (original branching stories, comprehension prompts, offline playable)
  3. **Brain and Mathematics Academy** (adaptive puzzles, hint-first pedagogy)
  4. **Science Explorer** (planets, dinosaurs, water cycle, 100% safe experiments with explicit Adult Supervision badges)
  5. **English Language Academy** (priority module: phonics, pronunciation, gentle grammar correction, personal vocabulary bank)
  6. **General Knowledge World** (verified facts, Indian GK, daily 5-question quizzes)
  7. **Creativity and Problem Solving** ("What If?" imagination studio, hint-before-answer riddles)
  8. **Daily Growth Coach** (kindness, hygiene, manners, gratitude, outdoor play — no manipulative streaks or sibling ranking)
- **Modular, Provider-Independent Multilingual Voicebot**:
  - Supports **Indian English (`en-IN`)**, **Hindi (`hi`)**, and a **Parent-Configurable 3rd Regional Indian Language** (extensible catalog of 10 regional languages; Punjabi `pa` is configured as the initial demonstration default and can be changed in Parent Settings without code changes).
  - Push-to-talk only (never always-on listening), interrupt AI speech anytime, repeat answers, live captions, text fallback, and **zero raw audio stored by default**.
- **Mandatory Backend Child Safety & Privacy**:
  - Deterministic child-safety engine + optional OpenAI Moderation API screening.
  - Blocks explicit/violent/hazardous prompts, redacts PII (phone numbers, addresses, passwords, school names), and enforces a calm **Distress Protocol** (never promises secrecy, encourages talking to a trusted parent/adult, displays "Ask Parent for Help", and logs a high-priority Parent Command Centre alert).
  - Strict backend child isolation (`child_id`-scoped JWT sessions cannot access sibling records or parent endpoints).
- **Parent Command Centre**:
  - Unified dashboard for both children, daily/weekly/monthly analytics, profile management, daily limits & module toggles, instant Pause/Resume access, configurable regional language & voice provider settings, safety alert review, JSON data export, retention cleanup, and history deletion.
- **Offline PWA Support**:
  - Installable Progressive Web App (`manifest.json` + `sw.js`) with offline educational packs (stories, quizzes, Brain Games) and automatic progress sync when connectivity returns.

---

## Project Structure

```text
zak-ak-ai-buddy/
├── .env.example                     # Configuration template (never commit .env)
├── start_zak_ak_buddy.bat           # One-click local Windows launcher
├── README.md
├── backend/
│   ├── alembic.ini                  # Database migrations config
│   ├── alembic/versions/0001_initial_schema.py  # All 17 PostgreSQL/SQLite tables
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint + SPA PWA static serving
│   │   ├── core/                    # config, database, security/JWT, ASGI rate limiter
│   │   ├── models/models.py         # 17 relational SQLAlchemy 2.0 models
│   │   ├── schemas/schemas.py       # Pydantic v2 validation schemas
│   │   ├── api/                     # auth, children, learning, ai, progress, parent, settings
│   │   └── services/
│   │       ├── ai/                  # prompt_library.py, orchestrator.py (OpenAI + Mock)
│   │       ├── voice/               # providers.py (STT, LangDetect, TTS interfaces)
│   │       ├── safety/              # safety_engine.py (PII, Distress, Moderation)
│   │       └── content/             # language_catalog.py, seed_data.py
│   └── tests/test_api_and_safety.py # Automated backend, isolation & child safety test suite
├── frontend/
│   ├── public/                      # manifest.json, sw.js, PWA SVG icons
│   ├── src/
│   │   ├── components/mascots/      # Blue Robot & Orange Robot SVG mascots
│   │   ├── components/voice/        # VoiceBuddyBar (Push-to-Talk, captions, language switcher)
│   │   ├── pages/child/             # Welcome, Home Dashboard, Achievements, Child Settings
│   │   ├── pages/modules/           # All 8 Core Modules + Offline Brain Games
│   │   ├── pages/parent/            # ParentLoginScreen, ParentDashboard (7 tabs)
│   │   ├── services/                # api.ts (offline cache & sync), voiceClient.ts
│   │   └── types/index.ts
│   └── dist/                        # Compiled production React PWA bundle
└── docs/
    ├── ARCHITECTURE.md              # Architecture & 17-table ERD
    ├── AI_PROMPT_LIBRARY.md         # Pedagogical & safety prompts
    ├── SAMSUNG_TAB_A9_GUIDE.md      # Tablet installation & hardware test checklist
    ├── DEPLOYMENT_AND_SECURITY.md   # Production deploy, DPDP privacy, test report, roadmap
    └── DEVELOPMENT_PROGRESS.md      # Phase-by-phase build log
```

---

## Local Setup & Running

### 1. Configure Environment Variables
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
- **Without `OPENAI_API_KEY`**: The app runs transparently in **Educational Mock Mode** (`provider_mode="mock"`) + Browser Web Speech Voice Mode so you can test every feature immediately without paid API calls.
- **With `OPENAI_API_KEY`**: Set `OPENAI_API_KEY=sk-...` in `.env` to activate live OpenAI GPT chat (`gpt-4o-mini`), OpenAI Moderation (`omni-moderation-latest`), Whisper STT (`whisper-1`), and OpenAI TTS (`tts-1`).
- **Database**: Defaults to zero-config local SQLite (`zak_ak_buddy.db`). For PostgreSQL/Supabase, set `DATABASE_URL=postgresql+psycopg2://...` and run `alembic upgrade head`.

### 2. Run the Application (Single Command)
Double-click `start_zak_ak_buddy.bat` or run:
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```
Open:
- **App (Child & Parent UI)**: `http://localhost:8000`
- **Interactive OpenAPI / Swagger Docs**: `http://localhost:8000/docs`

### 3. Development Mode (Frontend Hot Reload)
```powershell
cd frontend
npm run dev
```
Vite runs on `http://localhost:5173` and proxies `/api/*` to `http://127.0.0.1:8000`.

### 4. Parent Account Setup
- Register your parent account directly from **Parent Command Centre -> Create Account** (`POST /api/auth/register`), OR for local development only, set `SEED_DEMO_DATA=true` along with your own `DEMO_PARENT_EMAIL`, `DEMO_PARENT_PASSWORD`, and `DEMO_PARENT_PIN` in `.env`.
> **Important:** Never commit `.env` or use weak default passwords when deploying outside your home network.

---

## API Endpoint Summary

| Group | Endpoints |
|---|---|
| **Auth** | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `GET /api/auth/profiles-preview`, `POST /api/auth/child-session`, `POST /api/auth/verify-pin` |
| **Children** | `GET /api/children`, `POST /api/children`, `GET /api/children/{id}`, `PATCH /api/children/{id}`, `GET/PATCH /api/children/{id}/settings`, `GET /api/children/{id}/achievements` |
| **Learning** | `GET /api/modules`, `GET /api/modules/{id}`, `GET /api/lessons`, `GET /api/quizzes/{child_id}`, `POST /api/quizzes/submit`, `POST /api/learning/start`, `POST /api/learning/complete`, `POST /api/learning/activity`, `GET /api/learning/daily-challenge/{child_id}`, `GET /api/learning/offline-pack/{child_id}`, `POST /api/learning/offline-sync` |
| **AI & Voice** | `GET /api/ai/status`, `POST /api/ai/chat`, `POST /api/ai/voice/transcribe`, `POST /api/ai/voice/speak`, `POST /api/ai/voice/conversation` |
| **Progress** | `GET /api/progress/{child_id}`, `GET /api/progress/{child_id}/weekly`, `GET /api/progress/{child_id}/monthly`, `GET/POST /api/progress/{child_id}/vocabulary` |
| **Parent** | `GET /api/parent/dashboard`, `GET /api/parent/controls/{child_id}`, `PATCH /api/parent/controls`, `GET /api/parent/safety-events`, `POST /api/parent/safety-events/{id}/acknowledge`, `GET /api/parent/export/{child_id}`, `DELETE /api/parent/data/{child_id}`, `POST /api/parent/retention-cleanup`, `POST /api/parent/consent` |
| **Settings** | `GET /api/settings/languages`, `PATCH /api/settings/language`, `GET /api/settings/voice/{child_id}`, `PATCH /api/settings/voice` |
