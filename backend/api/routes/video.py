"""
video.py — POST /api/v1/analyze/video

Upload a short video, run the independent Face-Deepfake and AI-Generated detectors over sampled
frames and return one of four states (AUTHENTIC | FACE_DEEPFAKE | AI_GENERATED | INSUFFICIENT).
"""

import os
import tempfile

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from database import crud
from database.database import get_db

from config import settings
from detection.pipeline import get_pipeline
from detection.video_analyzer import analyze_video

router = APIRouter(prefix="/api/v1", tags=["Video"])


@router.post("/analyze/video", summary="Analyze a short video with the two independent detectors")
async def analyze_video_endpoint(
    file: UploadFile = File(..., description="mp4/mov/webm clip"),
    face_enabled: bool = Form(True),
    ai_enabled: bool = Form(True),
    mode: str = Form("balanced"),            # fast | balanced | accurate
    sensitivity: str = Form("medium"),       # low | medium | high
    db: AsyncSession = Depends(get_db),
):
    if not (face_enabled or ai_enabled):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Enable at least one detector.")

    suffix = os.path.splitext(file.filename or "")[1].lower() or ".mp4"
    limit = settings.MAX_VIDEO_MB * 1024 * 1024
    written = 0
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        while chunk := await file.read(1024 * 1024):
            written += len(chunk)
            if written > limit:
                raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                                    f"Video larger than {settings.MAX_VIDEO_MB} MB.")
            tmp.write(chunk)
        tmp.close()
        verdict = await run_in_threadpool(
            analyze_video, tmp.name, get_pipeline(), face_enabled, ai_enabled, mode, sensitivity
        )
        if verdict.state != "INSUFFICIENT":
            flagged = verdict.state in ("FACE_DEEPFAKE", "AI_GENERATED")
            await crud.create_detection(db, {
                "is_deepfake": flagged,
                "confidence": verdict.confidence or 0.0,
                "label": "DEEPFAKE" if flagged else "REAL",
                "source_app": f"video: {file.filename or 'upload'}"[:100],
                "faces_detected": 0,
                "inference_time_ms": round(verdict.latency_s * 1000, 1),
                "model_version": f"video-{verdict.mode}",
                "fake_type": verdict.state if flagged else None,
                "ai_frame_score": verdict.ai.score,
            })
        return verdict.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Video analysis failed")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Video analysis failed: {e}")
    finally:
        tmp.close()
        try:
            os.unlink(tmp.name)
        except OSError:
            pass
