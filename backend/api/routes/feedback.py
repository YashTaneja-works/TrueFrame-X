"""
feedback.py — User feedback loop ("was this result right?").

POST /api/v1/feedback        — Store a user's verdict on a result (+ the photo/video when the verdict was wrong)
GET  /api/v1/feedback/stats  — How often users agree with the detector

Media of wrong verdicts lands in settings.FEEDBACK_DIR/<real|fake>/<media_type>/ and is turned into a training
manifest by training/export_feedback.py, so the models can be retrained on the cases they got wrong.
"""

import json
import os
import time
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database import crud
from database.database import get_db

router = APIRouter(prefix="/api/v1/feedback", tags=["Feedback"])

USER_LABELS = {"REAL", "AI_GENERATED", "FACE_DEEPFAKE"}
MEDIA_TYPES = {"photo", "video", "frame"}
FAKE_PREDICTIONS = {"DEEPFAKE", "FACE_DEEPFAKE", "AI_GENERATED", "BOTH"}


def _is_correct(predicted_label: str, predicted_fake_type: Optional[str], user_label: str) -> bool:
    """Correct when real/fake agrees, and for fakes also the fake type (if one was shown)."""
    predicted_fake = predicted_label.upper() in FAKE_PREDICTIONS
    if user_label == "REAL":
        return not predicted_fake
    if not predicted_fake:
        return False
    shown = (predicted_fake_type or predicted_label).upper()
    return shown in (user_label, "BOTH", "DEEPFAKE")


async def _save_media(file: UploadFile, user_label: str, media_type: str) -> str:
    folder = Path(settings.FEEDBACK_DIR) / ("real" if user_label == "REAL" else "fake") / media_type
    folder.mkdir(parents=True, exist_ok=True)
    suffix = os.path.splitext(file.filename or "")[1].lower() or (".mp4" if media_type == "video" else ".jpg")
    path = folder / f"{time.strftime('%Y%m%d_%H%M%S')}_{user_label.lower()}{suffix}"
    limit = settings.MAX_VIDEO_MB * 1024 * 1024
    written = 0
    with open(path, "wb") as out:
        while chunk := await file.read(1024 * 1024):
            written += len(chunk)
            if written > limit:
                out.close()
                path.unlink(missing_ok=True)
                raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                                    f"File larger than {settings.MAX_VIDEO_MB} MB.")
            out.write(chunk)
    return str(path)


@router.post("", summary="Submit feedback on a detection result")
async def submit_feedback(
    user_label: str = Form(..., description="REAL | AI_GENERATED | FACE_DEEPFAKE"),
    predicted_label: str = Form(..., description="Verdict that was shown"),
    media_type: str = Form("photo", description="photo | video | frame"),
    predicted_fake_type: Optional[str] = Form(None),
    detection_id: Optional[int] = Form(None),
    scores: Optional[str] = Form(None, description='JSON, e.g. {"face": 0.4, "ai": 0.97}'),
    device_id: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None, description="The photo/video the verdict was about"),
    db: AsyncSession = Depends(get_db),
):
    user_label = user_label.upper()
    if user_label not in USER_LABELS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"user_label must be one of {sorted(USER_LABELS)}")
    if media_type not in MEDIA_TYPES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"media_type must be one of {sorted(MEDIA_TYPES)}")
    try:
        score_dict = json.loads(scores) if scores else None
    except ValueError:
        score_dict = None

    correct = _is_correct(predicted_label, predicted_fake_type, user_label)
    media_path = None
    if file is not None and file.filename and (not correct or settings.FEEDBACK_SAVE_CORRECT):
        media_path = await _save_media(file, user_label, media_type)

    record = await crud.create_feedback(db, {
        "detection_id": detection_id,
        "media_type": media_type,
        "predicted_label": predicted_label.upper(),
        "predicted_fake_type": predicted_fake_type.upper() if predicted_fake_type else None,
        "user_label": user_label,
        "is_correct": correct,
        "scores": score_dict,
        "media_path": media_path,
        "device_id": device_id,
    })
    logger.info(f"Feedback #{record.id}: shown={predicted_label} user={user_label} correct={correct} "
                f"media={'saved' if media_path else '-'}")
    return {"id": record.id, "is_correct": correct, "media_saved": media_path is not None}


@router.get("", summary="Recent feedback submitted from the app")
async def list_feedback(
    skip: int = 0,
    limit: int = 50,
    only_wrong: bool = False,
    db: AsyncSession = Depends(get_db),
):
    total, rows = await crud.list_feedback(db, skip=max(0, skip), limit=min(max(1, limit), 200), only_wrong=only_wrong)
    records = []
    for r in rows:
        d = r.to_dict()
        d["created_at"] = r.created_at.isoformat() + "Z" if r.created_at else None
        d["has_media"] = bool(r.media_path)
        d.pop("media_path", None)
        records.append(d)
    return {"total": total, "records": records}


@router.get("/stats", summary="Agreement between users and the detector")
async def feedback_stats(db: AsyncSession = Depends(get_db)):
    return await crud.get_feedback_stats(db)
