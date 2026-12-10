"""
metrics.py — Model evaluation metrics API for the research dashboard.

GET /api/v1/metrics/latest         — Latest evaluation run
GET /api/v1/metrics/history        — All evaluation history
GET /api/v1/metrics/training       — Training loss/accuracy curves
POST /api/v1/metrics/load          — Load results from evaluation_results.json
GET /api/v1/metrics/model-info     — Model architecture info
"""

import json
import time
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database.database import get_db
from database import crud
from config import settings


router = APIRouter(prefix="/api/v1/metrics", tags=["Metrics"])

EVALUATION_RESULTS_PATH = Path(settings.MODEL_PATH).parent / "evaluation_results.json"
TRAINING_HISTORY_PATH = Path(settings.MODEL_PATH).parent / "training_history.json"


# ── Schemas ────────────────────────────────────────────────────────────────────

class MetricsSummary(BaseModel):
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    auc_roc: Optional[float]
    avg_inference_ms: Optional[float]
    true_positive: int
    true_negative: int
    false_positive: int
    false_negative: int
    model_version: str
    dataset: str
    created_at: Optional[str]


class ModelInfo(BaseModel):
    name: str
    version: str
    backbone: str
    input_size: int
    threshold: float
    device: str
    parameters: Optional[int]
    is_loaded: bool


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.get("/latest", summary="Get the latest evaluation metrics")
async def get_latest_metrics(db: AsyncSession = Depends(get_db)):
    """Returns the most recent model evaluation stored in the database."""
    record = await crud.get_latest_metrics(db)
    if not record:
        # Try loading from file if DB is empty
        if EVALUATION_RESULTS_PATH.exists():
            return _load_metrics_from_file()
        raise HTTPException(status_code=404, detail="No metrics available. Run evaluate.py first.")
    return record.to_dict()


@router.get("/history", summary="Get all evaluation metric history")
async def get_metrics_history(db: AsyncSession = Depends(get_db)):
    records = await crud.get_all_metrics(db)
    return [r.to_dict() for r in records]


@router.get("/evaluation", summary="Load full evaluation results from JSON file")
async def get_evaluation_results():
    """Returns the full evaluation results including confusion matrix and latency."""
    if not EVALUATION_RESULTS_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail=(
                "evaluation_results.json not found. "
                "Run: python training/evaluate.py"
            ),
        )
    with open(EVALUATION_RESULTS_PATH) as f:
        return json.load(f)


@router.get("/training-history", summary="Get training loss/accuracy curves")
async def get_training_history():
    """Returns epoch-by-epoch training history for loss and accuracy plots."""
    path = TRAINING_HISTORY_PATH
    if not path.exists():
        # fall back to the newest per-run history written next to the checkpoints
        runs = sorted(path.parent.glob("*.history.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        path = runs[0] if runs else None
    if path is None:
        raise HTTPException(
            status_code=404,
            detail=(
                "training_history.json not found. "
                "Run: python training/train.py"
            ),
        )
    with open(path) as f:
        return json.load(f)


@router.post("/load", summary="Load evaluation results into database")
async def load_metrics_to_db(db: AsyncSession = Depends(get_db)):
    """Parses evaluation_results.json and stores it in the database."""
    if not EVALUATION_RESULTS_PATH.exists():
        raise HTTPException(status_code=404, detail="evaluation_results.json not found.")

    with open(EVALUATION_RESULTS_PATH) as f:
        data = json.load(f)

    metrics_data = {
        "accuracy": data["metrics"]["accuracy"],
        "precision": data["metrics"]["precision"],
        "recall": data["metrics"]["recall"],
        "f1_score": data["metrics"]["f1_score"],
        "auc_roc": data["metrics"].get("auc_roc"),
        "avg_inference_ms": data["latency"]["avg_ms"],
        "true_positive": data["confusion_matrix"]["true_positive"],
        "true_negative": data["confusion_matrix"]["true_negative"],
        "false_positive": data["confusion_matrix"]["false_positive"],
        "false_negative": data["confusion_matrix"]["false_negative"],
        "model_version": data["model"],
        "dataset": data["dataset"],
    }
    record = await crud.save_metrics(db, metrics_data)
    return {"message": "Metrics loaded successfully", "id": record.id}


@router.get("/model-info", response_model=ModelInfo, summary="Get model architecture info")
async def get_model_info():
    from detection.deepfake_model import get_model_manager
    import torch

    mgr = get_model_manager()
    device = "cuda" if torch.cuda.is_available() else "cpu"

    param_count = None
    if mgr.is_loaded and mgr.model:
        param_count = sum(p.numel() for p in mgr.model.parameters())

    return ModelInfo(
        name="DeepGuard EfficientNet-B4",
        version="efficientnet_b4_v1",
        backbone="efficientnet_b4",
        input_size=settings.MODEL_INPUT_SIZE,
        threshold=settings.DETECTION_THRESHOLD,
        device=device,
        parameters=param_count,
        is_loaded=mgr.is_loaded,
    )


def _load_metrics_from_file() -> dict:
    with open(EVALUATION_RESULTS_PATH) as f:
        data = json.load(f)
    return {
        "accuracy": data["metrics"]["accuracy"],
        "precision": data["metrics"]["precision"],
        "recall": data["metrics"]["recall"],
        "f1_score": data["metrics"]["f1_score"],
        "auc_roc": data["metrics"].get("auc_roc"),
        "avg_inference_ms": data["latency"]["avg_ms"],
        **data["confusion_matrix"],
        "model_version": data["model"],
        "dataset": data["dataset"],
        "created_at": None,
    }


_STARTED_AT = time.time()


@router.get("/config", summary="Detector thresholds and runtime info for the dashboard")
async def get_runtime_config():
    import torch

    fb = Path(settings.FEEDBACK_DIR)
    pool = {}
    for kind in ("real", "fake"):
        d = fb / kind
        pool[kind] = sum(1 for f in d.rglob("*") if f.is_file()) if d.exists() else 0
    return {
        "app": {"name": settings.APP_NAME, "version": settings.APP_VERSION},
        "uptime_s": round(time.time() - _STARTED_AT),
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "face_detector": {
            "model": settings.FACE_MODEL,
            "checkpoint": settings.FACE_CLIP_CKPT,
            "threshold": settings.DETECTION_THRESHOLD,
            "video_threshold": settings.FACE_VIDEO_THRESHOLD,
        },
        "ai_detector": {
            "enabled": settings.AI_FRAME_BRANCH,
            "threshold": settings.AI_FRAME_THRESHOLD,
            "video_threshold": settings.AI_VIDEO_THRESHOLD,
        },
        "bands": {
            "real_below": settings.DETECTION_THRESHOLD_LOW,
            "uncertain_until": settings.DETECTION_THRESHOLD_UNCERTAIN,
        },
        "limits": {"max_video_mb": settings.MAX_VIDEO_MB},
        "retraining_pool": pool,
    }
