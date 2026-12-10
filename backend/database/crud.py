"""
crud.py — Async CRUD operations for all database models.
Thin data-access layer used by API routes.
"""

from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, and_

from database.models import DetectionRecord, ModelMetrics, SystemLog, FeedbackRecord


# ── DetectionRecord ────────────────────────────────────────────────────────────

async def create_detection(db: AsyncSession, data: dict) -> DetectionRecord:
    record = DetectionRecord(**data)
    db.add(record)
    await db.flush()
    await db.refresh(record)
    return record


async def get_detections(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 50,
    device_id: Optional[str] = None,
    source_app: Optional[str] = None,
    only_deepfakes: bool = False,
) -> list[DetectionRecord]:
    query = select(DetectionRecord).order_by(desc(DetectionRecord.created_at))
    if device_id:
        query = query.where(DetectionRecord.device_id == device_id)
    if source_app:
        query = query.where(DetectionRecord.source_app == source_app)
    if only_deepfakes:
        query = query.where(DetectionRecord.is_deepfake == True)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


def _detection_filters(
    device_id=None, source_app=None, only_deepfakes=False, label=None,
    fake_type=None, q=None, hours=None,
):
    conds = []
    if device_id:
        conds.append(DetectionRecord.device_id == device_id)
    if source_app:
        conds.append(DetectionRecord.source_app == source_app)
    if only_deepfakes:
        conds.append(DetectionRecord.is_deepfake == True)
    if label:
        conds.append(DetectionRecord.label == label.upper())
    if fake_type:
        conds.append(DetectionRecord.fake_type == fake_type.upper())
    if q:
        like = f"%{q}%"
        conds.append(DetectionRecord.source_app.ilike(like) | DetectionRecord.device_id.ilike(like))
    if hours:
        conds.append(DetectionRecord.created_at >= datetime.utcnow() - timedelta(hours=hours))
    return conds


async def search_detections(db: AsyncSession, skip: int = 0, limit: int = 50, **filters):
    """Filtered page of detections plus the total number of matches (for real pagination)."""
    conds = _detection_filters(**filters)
    total = (await db.execute(select(func.count(DetectionRecord.id)).where(*conds))).scalar() or 0
    rows = (await db.execute(
        select(DetectionRecord).where(*conds)
        .order_by(desc(DetectionRecord.created_at), desc(DetectionRecord.id)).offset(skip).limit(limit)
    )).scalars().all()
    return total, rows


async def get_detection_window(db: AsyncSession, start: datetime, end: datetime):
    """Lightweight rows (no bboxes) for a time window, used for server-side aggregation."""
    cols = (DetectionRecord.created_at, DetectionRecord.is_deepfake, DetectionRecord.label,
            DetectionRecord.fake_type, DetectionRecord.confidence, DetectionRecord.inference_time_ms,
            DetectionRecord.source_app)
    return (await db.execute(
        select(*cols).where(and_(DetectionRecord.created_at >= start, DetectionRecord.created_at < end))
    )).all()


async def get_detection_by_id(db: AsyncSession, record_id: int) -> Optional[DetectionRecord]:
    result = await db.execute(
        select(DetectionRecord).where(DetectionRecord.id == record_id)
    )
    return result.scalar_one_or_none()


async def get_detection_stats(db: AsyncSession, hours: int = 24) -> dict:
    """Compute detection stats for the last N hours."""
    since = datetime.utcnow() - timedelta(hours=hours)
    total_result = await db.execute(
        select(func.count(DetectionRecord.id)).where(
            DetectionRecord.created_at >= since
        )
    )
    deepfake_result = await db.execute(
        select(func.count(DetectionRecord.id)).where(
            and_(DetectionRecord.created_at >= since, DetectionRecord.is_deepfake == True)
        )
    )
    avg_conf_result = await db.execute(
        select(func.avg(DetectionRecord.confidence)).where(
            and_(DetectionRecord.created_at >= since, DetectionRecord.is_deepfake == True)
        )
    )
    avg_latency_result = await db.execute(
        select(func.avg(DetectionRecord.inference_time_ms)).where(
            DetectionRecord.created_at >= since
        )
    )
    no_face_result = await db.execute(
        select(func.count(DetectionRecord.id)).where(
            and_(DetectionRecord.created_at >= since, DetectionRecord.label == "NO_FACE")
        )
    )
    total = total_result.scalar() or 0
    no_faces = no_face_result.scalar() or 0
    deepfakes = deepfake_result.scalar() or 0
    avg_conf = avg_conf_result.scalar() or 0.0
    avg_latency = avg_latency_result.scalar() or 0.0

    valid_analyzed = max(0, total - no_faces)
    real_detected = max(0, valid_analyzed - deepfakes)

    return {
        "total_analyzed": valid_analyzed,
        "deepfakes_detected": deepfakes,
        "real_detected": real_detected,
        "deepfake_rate": round(deepfakes / valid_analyzed, 4) if valid_analyzed > 0 else 0.0,
        "avg_confidence": round(float(avg_conf), 4),
        "avg_latency_ms": round(float(avg_latency), 2),
        "hours": hours,
        "no_faces_count": no_faces,
    }


# ── ModelMetrics ───────────────────────────────────────────────────────────────

async def save_metrics(db: AsyncSession, data: dict) -> ModelMetrics:
    record = ModelMetrics(**data)
    db.add(record)
    await db.flush()
    await db.refresh(record)
    return record


async def get_latest_metrics(db: AsyncSession) -> Optional[ModelMetrics]:
    result = await db.execute(
        select(ModelMetrics).order_by(desc(ModelMetrics.created_at)).limit(1)
    )
    return result.scalar_one_or_none()


async def get_all_metrics(db: AsyncSession) -> list[ModelMetrics]:
    result = await db.execute(
        select(ModelMetrics).order_by(desc(ModelMetrics.created_at))
    )
    return result.scalars().all()


# ── SystemLog ──────────────────────────────────────────────────────────────────

async def create_log(db: AsyncSession, level: str, message: str, module: str = None):
    log = SystemLog(level=level, message=message, module=module)
    db.add(log)
    await db.flush()


# ── FeedbackRecord ─────────────────────────────────────────────────────────────

async def list_feedback(db: AsyncSession, skip: int = 0, limit: int = 50, only_wrong: bool = False):
    conds = [FeedbackRecord.is_correct == False] if only_wrong else []
    total = (await db.execute(select(func.count(FeedbackRecord.id)).where(*conds))).scalar() or 0
    rows = (await db.execute(
        select(FeedbackRecord).where(*conds).order_by(desc(FeedbackRecord.created_at), desc(FeedbackRecord.id))
        .offset(skip).limit(limit)
    )).scalars().all()
    return total, rows


async def create_feedback(db: AsyncSession, data: dict) -> FeedbackRecord:
    record = FeedbackRecord(**data)
    db.add(record)
    await db.flush()
    await db.refresh(record)
    return record


async def get_feedback_stats(db: AsyncSession) -> dict:
    rows = (await db.execute(
        select(FeedbackRecord.media_type, FeedbackRecord.user_label, FeedbackRecord.is_correct, func.count())
        .group_by(FeedbackRecord.media_type, FeedbackRecord.user_label, FeedbackRecord.is_correct)
    )).all()
    total = sum(r[3] for r in rows)
    correct = sum(r[3] for r in rows if r[2])
    return {
        "total": total,
        "correct": correct,
        "wrong": total - correct,
        "agreement": round(correct / total, 4) if total else None,
        "breakdown": [{"media_type": m, "user_label": u, "is_correct": c, "count": n} for m, u, c, n in rows],
    }
