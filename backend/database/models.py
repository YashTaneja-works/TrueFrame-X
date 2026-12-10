"""
models.py — SQLAlchemy ORM models for the detection system.
Defines tables: DetectionRecord, ModelMetrics, SystemLog, FeedbackRecord.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, Float, String, DateTime, Boolean, Text, JSON
)
from sqlalchemy.sql import func

from database.database import Base


class DetectionRecord(Base):
    """
    Stores each frame detection result sent from the mobile app.
    One record per analyzed frame.
    """
    __tablename__ = "detection_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    # ── Detection result ──────────────────────────────────────────────
    is_deepfake = Column(Boolean, nullable=False)
    confidence = Column(Float, nullable=False)           # 0.0 – 1.0
    label = Column(String(20), nullable=False)           # "REAL" | "DEEPFAKE"

    # ── Source metadata ───────────────────────────────────────────────
    source_app = Column(String(100), nullable=True)      # e.g. "Instagram"
    device_id = Column(String(200), nullable=True)
    session_id = Column(String(100), nullable=True)

    # ── Face detection info ───────────────────────────────────────────
    faces_detected = Column(Integer, default=0)
    face_bboxes = Column(JSON, nullable=True)            # List of [x, y, w, h]

    # ── Performance ───────────────────────────────────────────────────
    inference_time_ms = Column(Float, nullable=True)    # End-to-end latency
    model_version = Column(String(50), default="efficientnet_b4_v1")

    # ── Verdict detail (added for the dashboard) ──────────────────────
    fake_type = Column(String(20), nullable=True)        # FACE_DEEPFAKE | AI_GENERATED | BOTH
    ai_frame_score = Column(Float, nullable=True)        # AI-generated-frame detector score 0–1

    # ── Timestamps ────────────────────────────────────────────────────
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "is_deepfake": self.is_deepfake,
            "confidence": round(self.confidence, 4),
            "label": self.label,
            "source_app": self.source_app,
            "device_id": self.device_id,
            "session_id": self.session_id,
            "faces_detected": self.faces_detected,
            "face_bboxes": self.face_bboxes,
            "inference_time_ms": self.inference_time_ms,
            "model_version": self.model_version,
            "fake_type": self.fake_type,
            "ai_frame_score": self.ai_frame_score,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ModelMetrics(Base):
    """
    Stores evaluation metrics computed during training/evaluation.
    Used by the research dashboard for accuracy graphs.
    """
    __tablename__ = "model_metrics"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    # ── Evaluation metrics ────────────────────────────────────────────
    accuracy = Column(Float, nullable=False)
    precision = Column(Float, nullable=False)
    recall = Column(Float, nullable=False)
    f1_score = Column(Float, nullable=False)
    auc_roc = Column(Float, nullable=True)
    avg_inference_ms = Column(Float, nullable=True)

    # ── Confusion matrix components ───────────────────────────────────
    true_positive = Column(Integer, default=0)
    true_negative = Column(Integer, default=0)
    false_positive = Column(Integer, default=0)
    false_negative = Column(Integer, default=0)

    # ── Training metadata ─────────────────────────────────────────────
    model_version = Column(String(50), nullable=False)
    dataset = Column(String(100), default="Celeb-DF-v2")
    epoch = Column(Integer, nullable=True)
    train_loss = Column(Float, nullable=True)
    val_loss = Column(Float, nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "accuracy": round(self.accuracy, 4),
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "f1_score": round(self.f1_score, 4),
            "auc_roc": round(self.auc_roc, 4) if self.auc_roc else None,
            "avg_inference_ms": self.avg_inference_ms,
            "true_positive": self.true_positive,
            "true_negative": self.true_negative,
            "false_positive": self.false_positive,
            "false_negative": self.false_negative,
            "model_version": self.model_version,
            "dataset": self.dataset,
            "epoch": self.epoch,
            "train_loss": self.train_loss,
            "val_loss": self.val_loss,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SystemLog(Base):
    """
    System event log — errors, warnings, info events.
    """
    __tablename__ = "system_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    level = Column(String(10), nullable=False)   # DEBUG/INFO/WARNING/ERROR
    message = Column(Text, nullable=False)
    module = Column(String(100), nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)


class FeedbackRecord(Base):
    """
    User feedback on a verdict ("was this right?"). Media of wrong verdicts is kept under
    settings.FEEDBACK_DIR/<real|fake>/<media_type>/ so training/export_feedback.py can feed it back into retraining.
    """
    __tablename__ = "feedback_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    detection_id = Column(Integer, nullable=True)            # DetectionRecord.id when the verdict came from /detect
    media_type = Column(String(20), nullable=False)          # "photo" | "video" | "frame"
    predicted_label = Column(String(30), nullable=False)     # verdict shown, e.g. "DEEPFAKE" / "AI_GENERATED" / "AUTHENTIC"
    predicted_fake_type = Column(String(20), nullable=True)  # FACE_DEEPFAKE | AI_GENERATED | BOTH
    user_label = Column(String(20), nullable=False)          # "REAL" | "AI_GENERATED" | "FACE_DEEPFAKE"
    is_correct = Column(Boolean, nullable=False)
    scores = Column(JSON, nullable=True)                     # e.g. {"face": 0.41, "ai": 0.97}
    media_path = Column(String(500), nullable=True)
    device_id = Column(String(200), nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "detection_id": self.detection_id,
            "media_type": self.media_type,
            "predicted_label": self.predicted_label,
            "predicted_fake_type": self.predicted_fake_type,
            "user_label": self.user_label,
            "is_correct": self.is_correct,
            "scores": self.scores,
            "media_path": self.media_path,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
