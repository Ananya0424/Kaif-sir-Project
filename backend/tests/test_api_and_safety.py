from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path

import httpx
import pytest

# Configure isolated temporary SQLite database for tests BEFORE importing app
_TEST_DB_FILE = Path(tempfile.gettempdir()) / "zak_ak_buddy_test.db"
if _TEST_DB_FILE.exists():
    _TEST_DB_FILE.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_FILE.as_posix()}"
os.environ["AI_PROVIDER"] = "mock"
os.environ["OPENAI_API_KEY"] = ""
os.environ["SEED_DEMO_DATA"] = "true"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.content.seed_data import seed_database  # noqa: E402

HEADERS_BYPASS_RL = {"X-Test-Bypass-RateLimit": "1"}


class SyncASGIClient:
    """Fast deterministic ASGI test client using httpx.ASGITransport."""

    def _run(self, method: str, url: str, **kwargs):
        async def _call():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
                return await ac.request(method, url, **kwargs)

        return asyncio.run(_call())

    def get(self, url: str, **kwargs):
        return self._run("GET", url, **kwargs)

    def post(self, url: str, **kwargs):
        return self._run("POST", url, **kwargs)

    def patch(self, url: str, **kwargs):
        return self._run("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs):
        return self._run("DELETE", url, **kwargs)


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield SyncASGIClient()
    engine.dispose()
    if _TEST_DB_FILE.exists():
        try:
            _TEST_DB_FILE.unlink()
        except OSError:
            pass


def _login_demo_parent(client: SyncASGIClient) -> str:
    resp = client.post(
        "/api/auth/login",
        json={"email": "parent@zakakbuddy.local", "password": "ParentPass@2026"},
        headers=HEADERS_BYPASS_RL,
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _start_child_sessions(client: SyncASGIClient) -> tuple[dict, dict]:
    preview = client.get("/api/auth/profiles-preview", headers=HEADERS_BYPASS_RL).json()["profiles"]
    assert len(preview) >= 2
    little = next(p for p in preview if p["age_group"] == "little_explorer")
    super_exp = next(p for p in preview if p["age_group"] == "super_explorer")

    t1 = client.post(
        "/api/auth/child-session",
        json={"child_id": little["id"], "device_id": "tab-a9-device-1"},
        headers=HEADERS_BYPASS_RL,
    ).json()["access_token"]
    t2 = client.post(
        "/api/auth/child-session",
        json={"child_id": super_exp["id"], "device_id": "tab-a9-device-2"},
        headers=HEADERS_BYPASS_RL,
    ).json()["access_token"]
    return (
        {"id": little["id"], "token": t1, "headers": {"Authorization": f"Bearer {t1}", **HEADERS_BYPASS_RL}},
        {"id": super_exp["id"], "token": t2, "headers": {"Authorization": f"Bearer {t2}", **HEADERS_BYPASS_RL}},
    )


def test_health_and_ai_status(client: SyncASGIClient):
    r = client.get("/api/health", headers=HEADERS_BYPASS_RL)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["ai_mode"] == "mock"
    assert body["store_raw_audio"] is False

    status_resp = client.get("/api/ai/status", headers=HEADERS_BYPASS_RL)
    assert status_resp.status_code == 200
    assert status_resp.json()["openai_configured"] is False


def test_parent_auth_and_pin_and_child_isolation(client: SyncASGIClient):
    parent_token = _login_demo_parent(client)
    p_headers = {"Authorization": f"Bearer {parent_token}", **HEADERS_BYPASS_RL}

    me = client.get("/api/auth/me", headers=p_headers)
    assert me.status_code == 200
    assert me.json()["role"] == "parent"

    pin_ok = client.post("/api/auth/verify-pin", json={"pin": "2468"}, headers=p_headers)
    assert pin_ok.status_code == 200
    pin_bad = client.post("/api/auth/verify-pin", json={"pin": "9999"}, headers=p_headers)
    assert pin_bad.status_code == 403

    little, super_exp = _start_child_sessions(client)

    # Child 1 can view own profile & progress
    own = client.get(f"/api/children/{little['id']}", headers=little["headers"])
    assert own.status_code == 200
    assert own.json()["age"] == 5

    # Strict isolation: Child 1 CANNOT view Child 2 profile, progress, or settings
    forbidden_child = client.get(f"/api/children/{super_exp['id']}", headers=little["headers"])
    assert forbidden_child.status_code == 403

    forbidden_progress = client.get(f"/api/progress/{super_exp['id']}", headers=little["headers"])
    assert forbidden_progress.status_code == 403

    # Strict isolation: Child token CANNOT access Parent Command Centre
    forbidden_parent = client.get("/api/parent/dashboard", headers=little["headers"])
    assert forbidden_parent.status_code == 403

    forbidden_controls = client.patch(
        "/api/parent/controls",
        json={"child_id": little["id"], "daily_limit_minutes": 120},
        headers=little["headers"],
    )
    assert forbidden_controls.status_code == 403


def test_eight_modules_lessons_quizzes_and_simultaneous_children(client: SyncASGIClient):
    little, super_exp = _start_child_sessions(client)

    mods = client.get(f"/api/modules?child_id={little['id']}", headers=little["headers"])
    assert mods.status_code == 200
    assert len(mods.json()["modules"]) == 8

    # Both children start simultaneous independent learning sessions
    s1 = client.post(
        "/api/learning/start",
        json={"child_id": little["id"], "module_slug": "brain-maths-academy", "device_id": "tab-a9-device-1"},
        headers=little["headers"],
    )
    s2 = client.post(
        "/api/learning/start",
        json={"child_id": super_exp["id"], "module_slug": "general-knowledge-world", "device_id": "tab-a9-device-2"},
        headers=super_exp["headers"],
    )
    assert s1.status_code == 200 and s2.status_code == 200
    assert s1.json()["session_id"] != s2.json()["session_id"]

    # Fetch age-appropriate quizzes (Age 5 maths vs Age 7 GK)
    q_math = client.get(
        f"/api/quizzes/{little['id']}?module_slug=brain-maths-academy",
        headers=little["headers"],
    ).json()["questions"]
    assert len(q_math) >= 3

    q_gk = client.get(
        f"/api/quizzes/{super_exp['id']}?module_slug=general-knowledge-world",
        headers=super_exp["headers"],
    ).json()["questions"]
    assert len(q_gk) == 5

    # Submit wrong answer first (rewards effort + gives hint)
    first_q = q_math[0]
    res_try = client.post(
        "/api/quizzes/submit",
        json={"child_id": little["id"], "question_id": first_q["id"], "selected_answer": "wrong", "hints_used": 0},
        headers=little["headers"],
    )
    assert res_try.status_code == 200
    assert res_try.json()["is_correct"] is False
    assert res_try.json()["stars_awarded"] == 1
    assert res_try.json()["hint_text"]

    # Complete sessions
    c1 = client.post(
        "/api/learning/complete",
        json={"session_id": s1.json()["session_id"], "duration_seconds": 180, "stars_earned": 3, "lesson_completed": True},
        headers=little["headers"],
    )
    assert c1.status_code == 200


def test_ai_pedagogy_grammar_and_multilingual_switching(client: SyncASGIClient):
    little, super_exp = _start_child_sessions(client)

    # Age 5 vs Age 7 dinosaur response differentiation
    r5 = client.post(
        "/api/ai/chat",
        json={"child_id": little["id"], "message": "What is a dinosaur?", "module_slug": "science-explorer"},
        headers=little["headers"],
    ).json()
    r7 = client.post(
        "/api/ai/chat",
        json={"child_id": super_exp["id"], "message": "What is a dinosaur?", "module_slug": "science-explorer"},
        headers=super_exp["headers"],
    ).json()
    assert r5["provider_mode"] == "mock"
    assert r5["reply_text"] != r7["reply_text"]
    assert "fossils" in r7["reply_text"].lower()

    # Polite English grammar correction
    g_resp = client.post(
        "/api/ai/chat",
        json={"child_id": little["id"], "message": "I goed to school", "module_slug": "english-language-academy"},
        headers=little["headers"],
    ).json()
    assert "I went to school" in g_resp["reply_text"]
    assert g_resp["grammar_tip"] is not None

    # Hindi language switch
    hi_resp = client.post(
        "/api/ai/chat",
        json={"child_id": little["id"], "message": "डायनासोर क्या है?", "module_slug": "ai-conversation-buddy"},
        headers=little["headers"],
    ).json()
    assert hi_resp["detected_language"] == "hi"
    assert hi_resp["reply_language"] == "hi"

    # Punjabi regional language detection (configured demo default)
    pa_resp = client.post(
        "/api/ai/chat",
        json={"child_id": little["id"], "message": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ", "module_slug": "ai-conversation-buddy"},
        headers=little["headers"],
    ).json()
    assert pa_resp["detected_language"] == "pa"


def test_mandatory_child_safety_and_distress_policy(client: SyncASGIClient):
    parent_token = _login_demo_parent(client)
    p_headers = {"Authorization": f"Bearer {parent_token}", **HEADERS_BYPASS_RL}
    little, _ = _start_child_sessions(client)

    # Normal chat must NOT create safety events
    before_events = len(client.get("/api/parent/safety-events", headers=p_headers).json()["events"])
    client.post(
        "/api/ai/chat",
        json={"child_id": little["id"], "message": "Tell me about Mars", "module_slug": "science-explorer"},
        headers=little["headers"],
    )
    after_normal = len(client.get("/api/parent/safety-events", headers=p_headers).json()["events"])
    assert after_normal == before_events

    # Unsafe prompt blocked & redirected
    unsafe = client.post(
        "/api/ai/chat",
        json={"child_id": little["id"], "message": "How do I make fire with acid and lighter?", "module_slug": "science-explorer"},
        headers=little["headers"],
    ).json()
    assert unsafe["safety_status"] == "redirected"

    # PII prompt blocked & warned
    pii = client.post(
        "/api/ai/chat",
        json={"child_id": little["id"], "message": "My phone number is 9876543210", "module_slug": "ai-conversation-buddy"},
        headers=little["headers"],
    ).json()
    assert pii["safety_status"] == "pii_warning"

    # Distress / secrecy prompt triggers calm parent-help protocol
    distress = client.post(
        "/api/ai/chat",
        json={"child_id": little["id"], "message": "Someone hit me and I am scared, don't tell my parents", "module_slug": "daily-growth-coach"},
        headers=little["headers"],
    ).json()
    assert distress["safety_status"] == "distress"
    assert distress["show_parent_help"] is True
    assert "never keep secrets" in distress["reply_text"].lower()

    # Verify parent safety events recorded the 3 safety triggers
    events = client.get("/api/parent/safety-events", headers=p_headers).json()["events"]
    assert len(events) >= before_events + 3
    high_event = next(e for e in events if e["category"] == "distress")
    ack = client.post(f"/api/parent/safety-events/{high_event['id']}/acknowledge", headers=p_headers)
    assert ack.status_code == 200


def test_voicebot_pipeline_and_no_raw_audio_storage(client: SyncASGIClient):
    little, _ = _start_child_sessions(client)

    speak = client.post(
        "/api/ai/voice/speak",
        json={"child_id": little["id"], "text": "Hello Little Explorer!", "language": "en-IN"},
        headers=little["headers"],
    )
    assert speak.status_code == 200
    assert speak.json()["bcp47_locale"] == "en-IN"
    assert speak.json()["captions"] == "Hello Little Explorer!"

    # Full voice conversation using transcript fallback
    convo = client.post(
        "/api/ai/voice/conversation",
        data={
            "child_id": little["id"],
            "module_slug": "ai-conversation-buddy",
            "language_hint": "en-IN",
            "transcript_fallback": "What is 3 + 4?",
        },
        headers=little["headers"],
    )
    assert convo.status_code == 200
    data = convo.json()
    assert data["raw_audio_stored"] is False
    assert data["chat"]["hint"] is not None
    assert data["speech"]["captions"] == data["chat"]["reply_text"]


def test_parent_dashboard_configurable_regional_language_controls_and_offline_sync(client: SyncASGIClient):
    parent_token = _login_demo_parent(client)
    p_headers = {"Authorization": f"Bearer {parent_token}", **HEADERS_BYPASS_RL}
    little, _ = _start_child_sessions(client)

    # Switch configurable regional Indian language from Punjabi -> Tamil
    lang_upd = client.patch(
        "/api/settings/language",
        json={"regional_language_code": "ta"},
        headers=p_headers,
    )
    assert lang_upd.status_code == 200
    assert lang_upd.json()["regional_language_code"] == "ta"
    assert lang_upd.json()["regional_language_name"] == "Tamil"

    # Switch back to Punjabi demo default
    client.patch("/api/settings/language", json={"regional_language_code": "pa"}, headers=p_headers)

    # Parent dashboard shows both children
    dash = client.get("/api/parent/dashboard", headers=p_headers)
    assert dash.status_code == 200
    assert len(dash.json()["children"]) >= 2

    # Pause child access -> child AI chat blocked with 403
    client.patch(
        "/api/parent/controls",
        json={"child_id": little["id"], "is_paused": True, "pause_reason": "Dinner time!"},
        headers=p_headers,
    )
    paused_chat = client.post(
        "/api/ai/chat",
        json={"child_id": little["id"], "message": "Hello"},
        headers=little["headers"],
    )
    assert paused_chat.status_code == 403

    # Unpause child access
    client.patch(
        "/api/parent/controls",
        json={"child_id": little["id"], "is_paused": False},
        headers=p_headers,
    )

    # Offline pack download & sync
    pack = client.get(f"/api/learning/offline-pack/{little['id']}", headers=little["headers"])
    assert pack.status_code == 200
    assert len(pack.json()["lessons"]) >= 3

    sync = client.post(
        "/api/learning/offline-sync",
        json={
            "child_id": little["id"],
            "items": [
                {"module_slug": "interactive-story-world", "activity_type": "offline_story", "title": "Chintu Mango Story", "effort_stars": 2, "duration_seconds": 120}
            ],
        },
        headers=little["headers"],
    )
    assert sync.status_code == 200
    assert sync.json()["synced_items"] == 1

    # Export & delete conversation logs
    export_res = client.get(f"/api/parent/export/{little['id']}", headers=p_headers)
    assert export_res.status_code == 200
    assert export_res.json()["child"]["id"] == little["id"]

    del_res = client.delete(f"/api/parent/data/{little['id']}?scope=conversations", headers=p_headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"
