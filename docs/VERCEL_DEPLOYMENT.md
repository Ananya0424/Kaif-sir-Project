# Deploying ZAK & AK AI Buddy on Vercel (Full-Stack HTTPS PWA)

Deploying on **Vercel** gives you **automatic HTTPS**, which is required by Android Chrome on both **Samsung Galaxy Tab A9** tablets for **Push-to-Talk microphone access** and **Install App (PWA)**.

---

## Architecture on Vercel
- **Frontend (Edge CDN)**: Built via `vercel.json` (`cd frontend && npm install && npm run build` -> `frontend/dist`).
- **Backend API (Python Serverless Function)**: `api/index.py` wraps the FastAPI ASGI app (`backend/app/main.py`) and serves all `/api/*` endpoints from the same HTTPS origin (zero CORS issues).
- **Dependencies**: Root `requirements.txt` installs only the lean runtime Python packages for fast cold starts.

---

## Step-by-Step Deployment

### 1. Push Latest Commit to GitHub
```powershell
cd "C:\Users\Lenovo\.gemini\antigravity\scratch\zak-ak-ai-buddy"
& "C:\Program Files\Git\cmd\git.exe" push origin main
```

### 2. Import Project in Vercel Dashboard
1. Go to https://vercel.com/new and sign in with GitHub.
2. Select your repository: **`kaif733/zak-ak-ai-buddy`**.
3. Leave **Root Directory** as `./` (default). Vercel automatically reads `vercel.json`.
4. Click **Deploy**!

> **Instant Demo Mode**: Even before adding environment variables, the app boots cleanly using writable `/tmp/zak_ak_buddy.db` and Educational Mock Mode so you can verify the live HTTPS URL right away.

### 3. Add Production Environment Variables in Vercel (Recommended Before Daily Use)
In **Vercel Project -> Settings -> Environment Variables**, add:

| Variable | Recommended Value | Notes |
|---|---|---|
| `APP_ENV` | `production` | Enables production mode |
| `DEBUG` | `false` | Hides internal debug details |
| `JWT_SECRET_KEY` | *(48-char random string)* | Generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `DATABASE_URL` | `postgresql+psycopg2://...` | Connect **Neon** or **Supabase** PostgreSQL (or add Neon from Vercel Storage — `POSTGRES_URL` is auto-detected!) |
| `OPENAI_API_KEY` | `sk-...` | Enables live GPT chat, Moderation, Whisper STT, and OpenAI TTS |
| `AI_PROVIDER` | `auto` | Uses OpenAI when key is present, falls back safely to mock if empty |
| `SEED_DEMO_DATA` | `true` (initial) / `false` (after creating your own parent account) | Seeds AK (Age 5) & ZAK (Age 7) on first boot if `true` |
| `DEMO_PARENT_EMAIL` | Your parent email | Only used if `SEED_DEMO_DATA=true` |
| `DEMO_PARENT_PASSWORD` | Strong unique password | Only used if `SEED_DEMO_DATA=true` |
| `DEMO_PARENT_PIN` | Your 4-digit PIN | Only used if `SEED_DEMO_DATA=true` |

After adding variables, click **Redeploy** in Vercel.

---

## Verify After Deployment
1. Open `https://<your-app>.vercel.app/api/health` -> verify `"status": "ok"`, `"hosting_mode": "vercel_serverless"`.
2. Open `https://<your-app>.vercel.app/` on **Tablet 1 (AK, Age 5)** and **Tablet 2 (ZAK, Age 7)** in Google Chrome -> tap **⋮ -> Install app**.
3. Test **Talk to My AI Buddy -> Push to Talk** (microphone permission works immediately over Vercel's HTTPS!).
