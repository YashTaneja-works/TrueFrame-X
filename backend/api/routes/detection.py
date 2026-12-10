"""
detection.py — Core detection API endpoint.

POST /api/v1/detect
  Receives a frame from the mobile app, runs the detection pipeline,
  stores the result, and returns the prediction.

POST /api/v1/detect/batch
  Batch processing for multiple frames.
"""

import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from database.database import get_db
from database import crud
from detection.pipeline import get_pipeline
from config import settings


router = APIRouter(prefix="/api/v1", tags=["Detection"])


# ── Request / Response Schemas ─────────────────────────────────────────────────

class DetectFrameRequest(BaseModel):
    """Request body for JSON-based frame upload (base64)."""
    image_base64: str = Field(..., description="Base64-encoded JPEG frame")
    source_app: Optional[str] = Field(None, description="Source app (e.g., 'Instagram')")
    device_id: Optional[str] = Field(None, description="Unique mobile device identifier")
    session_id: Optional[str] = Field(None, description="Monitoring session ID")
    scroll_hint: Optional[bool] = Field(False, description="Accessibility or gesture scroll event hint from client")
    face_enabled: bool = Field(True, description="Run the face-deepfake detector")
    ai_enabled: bool = Field(True, description="Run the AI-generated-video detector")
    still_photo: bool = Field(False, description="Gallery/camera photo, not a video or screen frame")


class FaceResult(BaseModel):
    confidence: float
    box: list[float]


class DetectResponse(BaseModel):
    record_id: int
    is_deepfake: bool
    confidence: float
    label: str                     # "REAL" | "DEEPFAKE" | "UNCERTAIN" | "NO_FACE"
    faces_detected: int
    face_results: list[FaceResult]
    inference_time_ms: float
    model_version: str
    threshold: float = 0.65
    spatial_artifact_score: float = 0.0
    frequency_artifact_score: float = 0.0
    blending_score: float = 0.0
    ai_generated_score: float = 0.0
    face_swap_risk: float = 0.0
    ai_generated_risk: float = 0.0
    modalities_used: list[str] = ["spatial_cnn", "frequency_fft", "boundary_seam", "generated_clip"]
    quality_valid: bool = True
    quality_score: float = 1.0
    quality_rejection_reason: Optional[str] = None
    notes: Optional[str] = None
    gradcam_image: Optional[str] = None
    is_reel_transition: bool = False
    reel_index: int = 1
    reel_frames_count: int = 1
    finalized_reel_verdict: Optional[str] = None
    finalized_reel_confidence: Optional[float] = None
    finalized_reel_notes: Optional[str] = None
    notification_title: Optional[str] = None
    notification_body: Optional[str] = None
    notification_level: Optional[str] = None
    haptic_vibration: bool = False
    # "FACE_DEEPFAKE" | "AI_GENERATED" | "BOTH" when label is DEEPFAKE, else null
    fake_type: Optional[str] = None
    finalized_reel_fake_type: Optional[str] = None
    ai_frame_score: Optional[float] = None


class BatchDetectRequest(BaseModel):
    frames: list[str] = Field(..., description="List of base64-encoded JPEG frames")
    source_app: Optional[str] = None
    device_id: Optional[str] = None
    session_id: Optional[str] = None


class BatchDetectResponse(BaseModel):
    total_frames: int
    deepfakes_detected: int
    results: list[DetectResponse]
    total_time_ms: float


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post(
    "/detect",
    response_model=DetectResponse,
    summary="Analyze a single video frame for deepfake content",
    description=(
        "Accepts a base64-encoded JPEG frame. Detects faces using MTCNN, "
        "classifies using EfficientNet-B4, and returns confidence scores."
    ),
)
async def detect_frame(
    request: DetectFrameRequest,
    db: AsyncSession = Depends(get_db),
):
    """Detect deepfake content in a single frame."""
    pipeline = get_pipeline()

    # Run detection pipeline
    result = pipeline.analyze_frame(
        request.image_base64,
        session_id=request.session_id,
        scroll_hint=request.scroll_hint or False,
        face_enabled=request.face_enabled,
        ai_enabled=request.ai_enabled,
        still_photo=request.still_photo,
    )

    if result.error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Frame processing failed: {result.error}",
        )

    # Store result in database
    db_data = {
        "is_deepfake": result.is_deepfake,
        "confidence": result.confidence,
        "label": result.label,
        "source_app": request.source_app,
        "device_id": request.device_id,
        "session_id": request.session_id,
        "faces_detected": result.faces_detected,
        "face_bboxes": result.face_boxes,
        "inference_time_ms": result.inference_time_ms,
        "model_version": result.model_version,
        "fake_type": result.fake_type,
        "ai_frame_score": result.ai_frame_score,
    }
    db_record = await crud.create_detection(db, db_data)

    logger.info(
        f"Detection: {result.label} ({result.confidence:.3f}) | "
        f"app={request.source_app} | id={db_record.id}"
    )

    return DetectResponse(
        record_id=db_record.id,
        is_deepfake=result.is_deepfake,
        confidence=result.confidence,
        label=result.label,
        faces_detected=result.faces_detected,
        face_results=[
            FaceResult(confidence=c, box=b)
            for c, b in zip(result.face_confidences, result.face_boxes)
        ],
        inference_time_ms=result.inference_time_ms,
        model_version=result.model_version,
        threshold=settings.DETECTION_THRESHOLD,
        spatial_artifact_score=result.spatial_artifact_score,
        frequency_artifact_score=result.frequency_artifact_score,
        blending_score=result.blending_score,
        ai_generated_score=result.ai_generated_score,
        face_swap_risk=result.face_swap_risk,
        ai_generated_risk=result.ai_generated_risk,
        modalities_used=result.modalities_used,
        quality_valid=result.quality_valid,
        quality_score=result.quality_score,
        quality_rejection_reason=result.quality_rejection_reason,
        notes=result.notes,
        gradcam_image=result.gradcam_image,
        is_reel_transition=result.is_reel_transition,
        reel_index=result.reel_index,
        reel_frames_count=result.reel_frames_count,
        finalized_reel_verdict=result.finalized_reel_verdict,
        finalized_reel_confidence=result.finalized_reel_confidence,
        finalized_reel_notes=result.finalized_reel_notes,
        notification_title=result.notification_title,
        notification_body=result.notification_body,
        notification_level=result.notification_level,
        haptic_vibration=result.haptic_vibration,
        fake_type=result.fake_type,
        finalized_reel_fake_type=result.finalized_reel_fake_type,
        ai_frame_score=result.ai_frame_score,
    )


@router.post(
    "/detect/upload",
    response_model=DetectResponse,
    summary="Upload a frame file for deepfake detection",
)
async def detect_frame_upload(
    file: UploadFile = File(..., description="JPEG/PNG frame image"),
    source_app: Optional[str] = Form(None),
    device_id: Optional[str] = Form(None),
    session_id: Optional[str] = Form(None),
    scroll_hint: Optional[bool] = Form(False),
    db: AsyncSession = Depends(get_db),
):
    """Detect deepfake content from an uploaded image file."""
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File must be an image (JPEG/PNG).",
        )

    image_bytes = await file.read()
    pipeline = get_pipeline()
    result = pipeline.analyze_frame(
        image_bytes,
        session_id=session_id,
        scroll_hint=scroll_hint or False,
        still_photo=True,
    )

    db_data = {
        "is_deepfake": result.is_deepfake,
        "confidence": result.confidence,
        "label": result.label,
        "source_app": source_app,
        "device_id": device_id,
        "session_id": session_id,
        "faces_detected": result.faces_detected,
        "face_bboxes": result.face_boxes,
        "inference_time_ms": result.inference_time_ms,
        "model_version": result.model_version,
        "fake_type": result.fake_type,
        "ai_frame_score": result.ai_frame_score,
    }
    db_record = await crud.create_detection(db, db_data)

    return DetectResponse(
        record_id=db_record.id,
        is_deepfake=result.is_deepfake,
        confidence=result.confidence,
        label=result.label,
        faces_detected=result.faces_detected,
        face_results=[
            FaceResult(confidence=c, box=b)
            for c, b in zip(result.face_confidences, result.face_boxes)
        ],
        inference_time_ms=result.inference_time_ms,
        model_version=result.model_version,
        threshold=settings.DETECTION_THRESHOLD,
        spatial_artifact_score=result.spatial_artifact_score,
        frequency_artifact_score=result.frequency_artifact_score,
        blending_score=result.blending_score,
        ai_generated_score=result.ai_generated_score,
        face_swap_risk=result.face_swap_risk,
        ai_generated_risk=result.ai_generated_risk,
        modalities_used=result.modalities_used,
        quality_valid=result.quality_valid,
        quality_score=result.quality_score,
        quality_rejection_reason=result.quality_rejection_reason,
        notes=result.notes,
        gradcam_image=result.gradcam_image,
        is_reel_transition=result.is_reel_transition,
        reel_index=result.reel_index,
        reel_frames_count=result.reel_frames_count,
        finalized_reel_verdict=result.finalized_reel_verdict,
        finalized_reel_confidence=result.finalized_reel_confidence,
        finalized_reel_notes=result.finalized_reel_notes,
        notification_title=result.notification_title,
        notification_body=result.notification_body,
        notification_level=result.notification_level,
        haptic_vibration=result.haptic_vibration,
        fake_type=result.fake_type,
        finalized_reel_fake_type=result.finalized_reel_fake_type,
        ai_frame_score=result.ai_frame_score,
    )


@router.post(
    "/detect/batch",
    response_model=BatchDetectResponse,
    summary="Analyze multiple frames in a single request",
)
async def detect_batch(
    request: BatchDetectRequest,
    db: AsyncSession = Depends(get_db),
):
    """Batch detection for multiple frames (max 10 per request)."""
    if len(request.frames) > 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 10 frames per batch request.",
        )

    pipeline = get_pipeline()
    results = []
    t_total = time.perf_counter()

    for frame_b64 in request.frames:
        result = pipeline.analyze_frame(frame_b64)
        db_data = {
            "is_deepfake": result.is_deepfake,
            "confidence": result.confidence,
            "label": result.label,
            "source_app": request.source_app,
            "device_id": request.device_id,
            "session_id": request.session_id,
            "faces_detected": result.faces_detected,
            "face_bboxes": result.face_boxes,
            "inference_time_ms": result.inference_time_ms,
            "model_version": result.model_version,
        }
        db_record = await crud.create_detection(db, db_data)
        results.append(DetectResponse(
            record_id=db_record.id,
            is_deepfake=result.is_deepfake,
            confidence=result.confidence,
            label=result.label,
            faces_detected=result.faces_detected,
            face_results=[
                FaceResult(confidence=c, box=b)
                for c, b in zip(result.face_confidences, result.face_boxes)
            ],
            inference_time_ms=result.inference_time_ms,
            model_version=result.model_version,
            threshold=settings.DETECTION_THRESHOLD,
            spatial_artifact_score=result.spatial_artifact_score,
            frequency_artifact_score=result.frequency_artifact_score,
            blending_score=result.blending_score,
            notes=result.notes,
            notification_title=result.notification_title,
            notification_body=result.notification_body,
            notification_level=result.notification_level,
            haptic_vibration=result.haptic_vibration,
            fake_type=result.fake_type,
            finalized_reel_fake_type=result.finalized_reel_fake_type,
            ai_frame_score=result.ai_frame_score,
        ))

    total_ms = (time.perf_counter() - t_total) * 1000

    return BatchDetectResponse(
        total_frames=len(results),
        deepfakes_detected=sum(1 for r in results if r.is_deepfake),
        results=results,
        total_time_ms=round(total_ms, 2),
    )
