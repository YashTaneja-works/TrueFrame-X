"""
history.py — Detection history and records API endpoints.

GET /api/v1/history          — Paginated detection records
GET /api/v1/history/{id}     — Single record by ID
GET /api/v1/history/stats    — Aggregate statistics
DELETE /api/v1/history       — Clear history (development only)
"""

import math
from collections import Counter
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database.database import get_db
from database import crud


router = APIRouter(prefix="/api/v1/history", tags=["History"])


# ── Response Schemas ───────────────────────────────────────────────────────────

class DetectionRecordOut(BaseModel):
    id: int
    is_deepfake: bool
    confidence: float
    label: str
    source_app: Optional[str]
    device_id: Optional[str]
    session_id: Optional[str]
    faces_detected: int
    inference_time_ms: Optional[float]
    model_version: str
    fake_type: Optional[str] = None
    ai_frame_score: Optional[float] = None
    created_at: Optional[str]

    class Config:
        from_attributes = True


class HistoryResponse(BaseModel):
    total: int
    skip: int
    limit: int
    records: list[DetectionRecordOut]


class StatsResponse(BaseModel):
    total_analyzed: int
    deepfakes_detected: int
    real_detected: int
    deepfake_rate: float
    avg_confidence: float
    avg_latency_ms: float
    hours: int
    no_faces_count: int = 0


# ── Routes ────────────────────────────────────────────────────────────────────

def _iso_utc(dt) -> Optional[str]:
    """Timestamps are stored as naive UTC; mark them so browsers don't read them as local time."""
    return dt.isoformat() + "Z" if dt else None


@router.get(
    "",
    response_model=HistoryResponse,
    summary="Get paginated detection history",
)
async def get_history(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(50, ge=1, le=200, description="Page size"),
    device_id: Optional[str] = Query(None, description="Filter by device ID"),
    source_app: Optional[str] = Query(None, description="Filter by source app"),
    only_deepfakes: bool = Query(False, description="Show only deepfake detections"),
    label: Optional[str] = Query(None, description="REAL | DEEPFAKE | NO_FACE"),
    fake_type: Optional[str] = Query(None, description="FACE_DEEPFAKE | AI_GENERATED | BOTH"),
    q: Optional[str] = Query(None, max_length=100, description="Search source app / device"),
    hours: Optional[int] = Query(None, ge=1, le=8760, description="Only the last N hours"),
    db: AsyncSession = Depends(get_db),
):
    total, records = await crud.search_detections(
        db, skip=skip, limit=limit, device_id=device_id, source_app=source_app,
        only_deepfakes=only_deepfakes, label=label, fake_type=fake_type, q=q, hours=hours,
    )
    out = []
    for record in records:
        d = record.to_dict()
        d["created_at"] = _iso_utc(record.created_at)
        out.append(DetectionRecordOut(**{k: v for k, v in d.items() if k in DetectionRecordOut.model_fields}))
    return HistoryResponse(total=total, skip=skip, limit=limit, records=out)


def _pct(values: list, p: float) -> Optional[float]:
    if not values:
        return None
    vals = sorted(values)
    return round(vals[min(len(vals) - 1, math.ceil(p * len(vals)) - 1)], 1)


def _summarize(rows) -> dict:
    scored = [r for r in rows if r.label not in ("NO_FACE", "UNCERTAIN")]
    flagged = [r for r in scored if r.is_deepfake]
    lat = [r.inference_time_ms for r in rows if r.inference_time_ms]
    return {
        "checks": len(rows),
        "no_face": sum(1 for r in rows if r.label == "NO_FACE"),
        "uncertain": sum(1 for r in rows if r.label == "UNCERTAIN"),
        "flagged": len(flagged),
        "authentic": len(scored) - len(flagged),
        "flag_rate": round(len(flagged) / len(scored), 4) if scored else None,
        "latency_p50_ms": _pct(lat, 0.5),
        "latency_p95_ms": _pct(lat, 0.95),
        "by_fake_type": dict(Counter((r.fake_type or "UNSPECIFIED") for r in flagged)),
    }


@router.get("/summary", summary="Totals for a window, compared with the previous window")
async def get_summary(
    hours: int = Query(24, ge=1, le=8760),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.utcnow()
    cur = await crud.get_detection_window(db, now - timedelta(hours=hours), now + timedelta(minutes=1))
    prev = await crud.get_detection_window(db, now - timedelta(hours=2 * hours), now - timedelta(hours=hours))
    apps = Counter(r.source_app or "Unknown" for r in cur)
    return {
        "hours": hours,
        "current": _summarize(cur),
        "previous": _summarize(prev),
        "top_sources": [{"source": k, "count": v} for k, v in apps.most_common(6)],
    }


@router.get("/timeseries", summary="Detections per time bucket")
async def get_timeseries(
    hours: int = Query(24, ge=1, le=8760),
    db: AsyncSession = Depends(get_db),
):
    # ~24-60 buckets whatever the window: hourly up to 2 days, then 6-hourly, then daily
    step_h = 1 if hours <= 48 else 6 if hours <= 24 * 14 else 24
    now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    start = now - timedelta(hours=hours)
    if step_h > 1:
        start -= timedelta(hours=start.hour % step_h)
    rows = await crud.get_detection_window(db, start, now + timedelta(hours=1))
    buckets: dict = {}
    t = start
    while t <= now:
        buckets[t] = {"t": t.isoformat() + "Z", "authentic": 0, "flagged": 0, "uncertain": 0, "no_face": 0, "latency_sum": 0.0, "latency_n": 0}
        t += timedelta(hours=step_h)
    for r in rows:
        offset = int((r.created_at - start).total_seconds() // 3600)
        b = buckets.get(start + timedelta(hours=(offset // step_h) * step_h))
        if not b:
            continue
        if r.label == "NO_FACE":
            b["no_face"] += 1
        elif r.label == "UNCERTAIN":
            b["uncertain"] += 1
        elif r.is_deepfake:
            b["flagged"] += 1
        else:
            b["authentic"] += 1
        if r.inference_time_ms:
            b["latency_sum"] += r.inference_time_ms
            b["latency_n"] += 1
    points = []
    for b in buckets.values():
        n = b.pop("latency_n")
        total = b.pop("latency_sum")
        b["avg_latency_ms"] = round(total / n, 1) if n else None
        points.append(b)
    return {"hours": hours, "step_hours": step_h, "points": points}


@router.get(
    "/stats",
    response_model=StatsResponse,
    summary="Get detection statistics",
)
async def get_stats(
    hours: int = Query(24, ge=1, le=720, description="Time window in hours"),
    db: AsyncSession = Depends(get_db),
):
    stats = await crud.get_detection_stats(db, hours=hours)
    return StatsResponse(**stats)


@router.get(
    "/{record_id}",
    response_model=DetectionRecordOut,
    summary="Get a specific detection record",
)
async def get_record(
    record_id: int,
    db: AsyncSession = Depends(get_db),
):
    record = await crud.get_detection_by_id(db, record_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Detection record {record_id} not found.",
        )
    d = record.to_dict()
    d["created_at"] = _iso_utc(record.created_at)
    return DetectionRecordOut(**{k: v for k, v in d.items() if k in DetectionRecordOut.model_fields})
