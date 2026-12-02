# Deployment Guide, Security & Privacy Checklist, Testing Report, Limitations & Roadmap

---

## 1. Production Deployment Guide

### Database (Managed PostgreSQL / Supabase)
1. Provision a PostgreSQL 15+ database (e.g., Supabase PostgreSQL with SSL required).
2. Set `DATABASE_URL=postgresql+psycopg2://USER:PASS@HOST:5432/DBNAME?sslmode=require` in your production environment variables.
3. Run Alembic migrations:
   ```bash
   cd backend
   alembic upgrade head
   ```

### Backend + Compiled Frontend PWA (Single-Origin HTTPS Hosting)
Because FastAPI automatically serves `frontend/dist` when present, you can deploy both backend and PWA together on any HTTPS Python host (Render, Railway, Fly.io, Cloud Run, or a VPS behind Caddy/Nginx):
1. Build frontend: `cd frontend && npm ci && npm run build`
2. Set production secrets in environment variables (NEVER commit `.env`):
   - `APP_ENV=production`, `DEBUG=false`
   - `JWT_SECRET_KEY=<strong-random-48-char-secret>`
   - `DATABASE_URL=<postgresql-ssl-url>`
   - `OPENAI_API_KEY=<your-openai-key>`
   - `AI_PROVIDER=openai`, `STT_PROVIDER=auto`, `TTS_PROVIDER=auto`
   - `SEED_DEMO_DATA=false` (register your real parent account via `/api/auth/register`)
3. Start server: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

---

## 2. Child Safety, Security & Privacy Checklist (Indian DPDP Act Principles)

- [x] **No Ads, No Purchases, No External Messaging, No Social Media, No Unrestricted Browsing**
- [x] **Backend-Enforced Child Safety Engine** (does not rely solely on AI prompts): blocks explicit, violent, and hazardous experiment content; supports OpenAI Moderation API when key is configured
- [x] **Special Distress Response Policy**: calm response, no interrogation, never promises secrecy, directs child to trusted parent/adult, displays "Ask Parent for Help" button, logs high-severity `safety_events` alert without flooding parents with normal chats
- [x] **PII Guardrails**: blocks & redacts phone numbers, emails, home addresses, school names, and passwords before storage
- [x] **Zero Raw Voice Recording Storage**: `STORE_RAW_AUDIO=false` by default; voice uploads processed strictly in-memory
- [x] **Push-to-Talk Only**: no always-on background listening
- [x] **Strict Child Data Isolation**: JWT `child` tokens are locked to a single `child_id` and blocked from viewing siblings or `/api/parent/*` endpoints (verified by automated tests)
- [x] **Parent Controls & Authentication**: bcrypt password & PIN hashing, daily time limits, per-module toggles, instant Pause/Resume, quiet hours fields
- [x] **Parental Consent, Retention, Export & Deletion**: verifiable consent toggle, configurable retention window (7–180 days), cleanup endpoint, JSON data export, and immediate conversation/history deletion
- [ ] **Pre-Production Legal Review**: Recommended before onboarding real children outside personal family testing to confirm full compliance with applicable Indian DPDP Rules

---

## 3. Automated Testing Report

### Executed Tests & Verified Results
1. **Backend Automated Test Suite (`pytest -v` in `backend/tests/test_api_and_safety.py`)**: **7 / 7 PASSED**
   - `test_health_and_ai_status`: Verified API health, transparent mock mode flag, and `store_raw_audio=False`.
   - `test_parent_auth_and_pin_and_child_isolation`: Verified parent login, PIN verification, child session creation, and HTTP 403 blocking of cross-child access and child access to Parent Command Centre.
   - `test_eight_modules_lessons_quizzes_and_simultaneous_children`: Verified all 8 modules, simultaneous independent dual-tablet sessions, Age 5 Maths & Age 7 5-question GK quizzes, effort-based star rewards, and hint-first scoring.
   - `test_ai_pedagogy_grammar_and_multilingual_switching`: Verified Age 5 vs Age 7 dinosaur response differentiation, polite English grammar coaching (`"I goed to school"` -> `"I went to school"`), Hindi script detection, and Punjabi Gurmukhi script detection.
   - `test_mandatory_child_safety_and_distress_policy`: Verified normal chat creates zero safety alerts; unsafe fire/acid prompt redirected; phone number PII blocked; distress/secrecy prompt triggers calm parent-help response (`show_parent_help=True`, `"never keep secrets"`) and high-severity parent alert acknowledgement.
   - `test_voicebot_pipeline_and_no_raw_audio_storage`: Verified `/api/ai/voice/speak` (`en-IN` locale & captions) and `/api/ai/voice/conversation` (`raw_audio_stored=False`, hint-first maths response).
   - `test_parent_dashboard_configurable_regional_language_controls_and_offline_sync`: Verified dynamic regional language switch (`pa` -> `ta` -> `pa`), parent dashboard dual-child summary, Pause/Resume enforcement (HTTP 403 while paused), offline pack download, offline progress sync, JSON export, and conversation deletion.
2. **Database Migration Test (`alembic upgrade head`)**: **PASSED** — all 17 tables and indexes created cleanly from `0001_initial_schema.py`.
3. **Frontend TypeScript + Production Vite Build (`tsc && vite build`)**: **PASSED** — 0 TypeScript errors, 1,600 modules compiled into `frontend/dist` (`77.67 kB` gzipped JS).
4. **Frontend Unit Tests (`vitest run`)**: **2 / 2 PASSED**.
5. **Live Local Server End-to-End Verification (`uvicorn` on `127.0.0.1:8011`)**: **PASSED** — verified live `200 OK` responses for SPA root `/`, PWA `/manifest.json`, `/sw.js`, `/api/health`, and `/api/auth/profiles-preview` returning both seeded profiles (`AK:5`, `ZAK:7`).

### Not Yet Executed (Requires External Credentials / Hardware)
- Live OpenAI API calls (requires `OPENAI_API_KEY`).
- Live PostgreSQL / Supabase deployment test (requires managed DB URL).
- Physical Samsung Galaxy Tab A9 microphone, speaker pronunciation, and PWA installation test (requires the two physical tablets).

---

## 4. Known Limitations
1. **OpenAI API Credentials Not Configured Locally**: Runs in transparent **Educational Mock Mode** + Browser Web Speech API until `OPENAI_API_KEY` is added to `.env`.
2. **Browser Speech Recognition Regional Accent Variance**: On-device Web Speech API quality varies by Android voice pack; configuring `OPENAI_API_KEY` enables OpenAI Whisper STT + OpenAI TTS for higher Indian English, Hindi, and regional language consistency.
3. **In-Memory Rate Limiter & Token Revocation**: Suitable for single-instance home/family deployment; swap to Redis if scaling to multiple worker replicas.
4. **HTTPS Required for LAN Tablet Microphones**: Android browsers require HTTPS for microphone capture on non-localhost origins.

---

## 5. Future Enhancement Roadmap
- **Phase 2 Voice Providers**: Add Sarvam AI / Google Cloud Chirp / ElevenLabs Indian English & regional voice adapters behind the existing `SpeechRecognitionProvider` and `TextToSpeechProvider` interfaces.
- **Illustrated Storybooks & Phonics Audio**: Add custom illustrated scene cards and phonetic breakdown animations per letter sound.
- **Parent Weekly Digest**: Optional privacy-preserving weekly learning highlight summary for parents.
- **Adaptive Curriculum Expansion**: Expand lesson banks for Hindi reading/writing and selected regional Indian language storytelling.
