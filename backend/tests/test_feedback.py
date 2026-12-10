"""
test_feedback.py — User feedback loop (POST /api/v1/feedback, GET /api/v1/feedback/stats).

Runs the feedback router on its own app with a throw-away SQLite DB and feedback folder (no models loaded).
"""

import sys
import asyncio
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import settings
from database.database import Base, get_db
from api.routes import feedback
from api.routes.feedback import _is_correct


def test_is_correct_rules():
    assert _is_correct("REAL", None, "REAL")
    assert _is_correct("AUTHENTIC", None, "REAL")
    assert not _is_correct("DEEPFAKE", "AI_GENERATED", "REAL")
    assert _is_correct("DEEPFAKE", "AI_GENERATED", "AI_GENERATED")
    assert not _is_correct("DEEPFAKE", "AI_GENERATED", "FACE_DEEPFAKE")
    assert _is_correct("DEEPFAKE", "BOTH", "FACE_DEEPFAKE")
    assert _is_correct("DEEPFAKE", None, "AI_GENERATED")      # untyped fake verdict counts for either type
    assert not _is_correct("UNCERTAIN", None, "AI_GENERATED")
    assert not _is_correct("AUTHENTIC", None, "FACE_DEEPFAKE")


def test_feedback_endpoint_saves_wrong_media(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "FEEDBACK_DIR", str(tmp_path / "feedback"))
    engine = create_async_engine(f"sqlite+aiosqlite:///{(tmp_path / 'fb.db').as_posix()}")
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def init():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    asyncio.run(init())

    async def override_db():
        async with Session() as s:
            yield s
            await s.commit()

    app = FastAPI()
    app.include_router(feedback.router)
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as c:
        # wrong verdict (real class photo flagged AI) -> media kept under real/photo/
        r = c.post("/api/v1/feedback", data={"user_label": "REAL", "predicted_label": "DEEPFAKE",
                                             "predicted_fake_type": "AI_GENERATED", "media_type": "photo",
                                             "scores": '{"face": 0.98, "ai": 0.979}'},
                   files={"file": ("class.jpg", b"\xff\xd8fakejpeg", "image/jpeg")})
        assert r.status_code == 200, r.text
        assert r.json() == {"id": 1, "is_correct": False, "media_saved": True}
        assert len(list((tmp_path / "feedback" / "real" / "photo").iterdir())) == 1

        # correct verdict -> recorded, media not kept by default
        r = c.post("/api/v1/feedback", data={"user_label": "AI_GENERATED", "predicted_label": "AI_GENERATED",
                                             "media_type": "video"},
                   files={"file": ("a.mp4", b"0000", "video/mp4")})
        assert r.json()["is_correct"] is True and r.json()["media_saved"] is False

        assert c.post("/api/v1/feedback", data={"user_label": "MAYBE", "predicted_label": "REAL"}).status_code == 422

        s = c.get("/api/v1/feedback/stats").json()
        assert (s["total"], s["correct"], s["wrong"], s["agreement"]) == (2, 1, 1, 0.5)
    asyncio.run(engine.dispose())
