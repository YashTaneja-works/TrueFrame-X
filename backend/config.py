"""
config.py â€” Centralized configuration for the detection backend.
Reads from environment variables (.env file) with sensible defaults.
"""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    # â”€â”€ App â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    APP_NAME: str = "DeepGuard Detection API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # â”€â”€ Security â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    SECRET_KEY: str = "change-this-in-production-please"
    API_KEY: str = "deepguard-mobile-key-2024"

    # â”€â”€ Database â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    DATABASE_URL: str = f"sqlite+aiosqlite:///{BASE_DIR.as_posix()}/data/detections.db"
    SQLITE_PATH: str = str(BASE_DIR / "data" / "detections.db")

    # â”€â”€ Firebase (optional) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    FIREBASE_ENABLED: bool = False
    FIREBASE_CREDENTIALS_PATH: str = str(BASE_DIR / "firebase_credentials.json")
    FIREBASE_DATABASE_URL: str = ""

    # â”€â”€ Model â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    # Fine-tuned on FF++ c23 + DFDC (video AUC 0.717 vs 0.647 for the Celeb-DF-only deepfake_efficientnet_b4.pth on held-out FF++).
    MODEL_PATH: str = str(BASE_DIR / "models" / "deepfake_efficientnet_b4_reels.pth")
    MODEL_NAME: str = "efficientnet_b4"
    MODEL_INPUT_SIZE: int = 224
    DETECTION_THRESHOLD: float = 0.72       # Calibrated operational threshold for mobile reel streaming & video (catches subtle fakes)
    DETECTION_THRESHOLD_LOW: float = 0.38   # Below this a frame is certified REAL ([0.38, 0.72] is tight UNCERTAIN band)
    DETECTION_THRESHOLD_UNCERTAIN: float = 0.45
    TEMPERATURE_SCALING_T: float = 1.15     # Calibrated temperature scaling parameter for compressed domain
    DEVICE: str = "auto"                    # "auto", "cuda", "cpu"

    # "train_match" reproduces the crop the checkpoint was trained on (facenet extract_face:
    # tight box, proportional margin, bilinear resize). "square" is the old square+20px/LANCZOS crop.
    FACE_CROP_MODE: str = "train_match"
    # "legacy"     = max(face-swap risk, CLIP AI-gen risk) with heuristic boosts (old behaviour)
    # "cnn_anchor" = face-swap risk only (CNN anchored, FFT/seam may modulate); CLIP reported, not fused
    # "cnn_only"   = calibrated EfficientNet probability only
    # Pick the winner with evaluation/evaluate_reels.py on labelled reel recordings.
    FUSION_MODE: str = "cnn_only"
    FREQ_WEIGHT_SCALE: float = 0.25         # share of the FFT frequency score that enters the fusion (compression raises it on real reels)
    # "clip_ft" = CLIP ViT-B/16 with fine-tuned LayerNorms (models/face_clip_ft.pt, training/train_face_ft.py);
    # held-out video AUC FF++ 0.88 / DFDC 0.89 / SocialDF 0.64 vs EfficientNet 0.63 / - / 0.45. "efficientnet" = old score.
    FACE_MODEL: str = "clip_ft"
    # ViT-L/14 LayerNorm-tuned v6: trained across 8 sources (FF++, DFDC, FakeAVCeleb, Celeb-DF v2,
    # Google/Jigsaw DFD, Kinetics-700 hard negatives, SocialDF authentic Reels, and 94 user-labeled reels).
    # 5,263 held-out test videos: AUC 0.983 (98.3%), Accuracy 94.8%, Fakes Caught 94.9%, SocialDF Real FA 0.0%.
    FACE_CLIP_CKPT: str = "face_clip_ft_l14_v6.2.pt"
    # Calibrated operating threshold protecting unseen celebrity faces (0.65; fakes caught 94.9%, 0% FA on real reels)
    FACE_CLIP_THR: Optional[float] = 0.44

    # Whole-frame AI-generated-video branch (detection/ai_frame_detector.py). Raises the frame score to
    # the probe's probability and still produces a verdict when no face is visible.
    AI_FRAME_BRANCH: bool = True
    AI_FRAME_THRESHOLD: float = 0.85        # probe v2 (diverse real content): 89.5-96% unseen Sora2/Veo3.1 caught, 2.4% real clips of UNSEEN content classes flagged

    # â”€â”€ Video analyzer (api/routes/video.py, detection/video_analyzer.py) â”€â”€â”€â”€â”€
    # Calibrated decision threshold on aggregated video score (v3 model: 0.50)
    FACE_VIDEO_THRESHOLD: float = 0.70
    FACE_TTA: bool = True                   # average each face score with its horizontal flip (TTA)
    FACE_TRACKING: bool = False             # judge each person's face track separately in videos
    FACE_VIDEO_AGG: str = "mean"            # mean aggregation provides +10.9% gain on DFDC and +3.9% on FF++
    AI_VIDEO_THRESHOLD: float = 0.80        # same calibration as AI_FRAME_THRESHOLD (clip median of frame scores)
    MIN_VALID_FRAMES: int = 8               # fewer usable frames than this -> "Unable to determine"
    MIN_FLAGGED_FRAME_FRACTION: float = 0.7  # share of valid frames that must individually exceed threshold
    MAX_VIDEO_MB: int = 200
    # User feedback loop: media of verdicts marked wrong is saved here (<real|fake>/<media_type>/) for retraining
    FEEDBACK_DIR: str = str(BASE_DIR / "data" / "feedback")
    FEEDBACK_SAVE_CORRECT: bool = False     # also keep media when the user confirms the verdict

    # â”€â”€ Face Detection & Quality Gate â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    FACE_MARGIN: int = 20                   # Margin (px) around detected face
    MIN_FACE_SIZE: int = 120                # Minimum face dimension to process in screen capture (px)
    MIN_BLUR_LAPLACIAN: float = 3.0         # Calibrated for H.264 mobile reel streaming; blurry fakes must not be discarded as "low quality"
    REEL_MIN_VALID_FRAMES: int = 2          # Minimum quality frames before issuing confident Reel verdict (accommodates fast scrolls)
    REEL_FAKE_RATIO: float = 0.60           # Reel = DEEPFAKE when this share of its clean frames is individually DEEPFAKE
    REEL_REAL_RATIO: float = 0.30           # Reel = REAL when at most this share is flagged (tuned by training/eval_reel_level.py)
    MTCNN_THRESHOLDS: list = [0.6, 0.7, 0.7]

    # â”€â”€ Detection Pipeline â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    MAX_FACES_PER_FRAME: int = 5
    ENABLE_GRADCAM: bool = True             # Real-frame GradCAM heatmap enabled for XAI visualization
    BATCH_SIZE_INFERENCE: int = 4

    # â”€â”€ Rate Limiting â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    RATE_LIMIT_PER_MINUTE: int = 60     # Max API calls per minute per IP

    # â”€â”€ Logging â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = str(BASE_DIR / "logs" / "deepguard.log")

    # â”€â”€ CORS â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    CORS_ORIGINS: list = ["*"]           # Restrict in production

    # â”€â”€ Training â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    DATASET_PATH: str = str(BASE_DIR.parent / "datasets" / "Celeb-DF-v2")
    FRAMES_PER_VIDEO: int = 30           # Frames to extract per video
    TRAIN_BATCH_SIZE: int = 8
    TRAIN_EPOCHS: int = 20
    LEARNING_RATE: float = 1e-4
    WEIGHT_DECAY: float = 1e-4
    USE_AMP: bool = True                 # Automatic Mixed Precision (FP16)
    EARLY_STOPPING_PATIENCE: int = 5
    NUM_WORKERS: int = 4

    class Config:
        env_file = str(BASE_DIR / ".env")
        env_file_encoding = "utf-8"


settings = Settings()


def get_device() -> str:
    """Auto-detect the best compute device."""
    import torch
    if settings.DEVICE == "auto":
        if torch.cuda.is_available():
            return "cuda"
        return "cpu"
    return settings.DEVICE
