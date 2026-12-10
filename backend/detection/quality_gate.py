"""
quality_gate.py — Face Quality Assessment & Degradation Filter.

Rejects low-quality, blurred, tiny, or off-angle face crops before they reach
the forensic deepfake classification pipeline. Passing degraded crops into deepfake
classifiers is the #1 cause of false alarms on compressed social media reels.

References:
  - Plan Cause C7: "Reel-specific visual content (motion blur, low light, small faces)"
  - Plan Cause C13: "Face detection failures & jittery crops"
  - Final Improvement Report Phase 2 & 6: "Face Quality Filtering"
"""

import cv2
import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from loguru import logger

from config import settings


@dataclass
class QualityAssessment:
    """Detailed quality assessment for a detected face crop."""
    is_valid: bool
    quality_score: float                # Normalized score [0.0, 1.0]
    blur_score: float                   # Raw Laplacian variance
    face_width: int
    face_height: int
    aspect_ratio: float
    detector_confidence: float
    rejection_reasons: List[str] = field(default_factory=list)

    @property
    def primary_reason(self) -> Optional[str]:
        return self.rejection_reasons[0] if self.rejection_reasons else None


class FaceQualityGate:
    """
    Evaluates whether a cropped face possesses sufficient spatial resolution,
    focus sharpness, and texture coherence for trustworthy deepfake forensics.
    """

    def __init__(
        self,
        min_face_dim: int = None,           # Minimum width & height in original image pixels (settings.MIN_FACE_SIZE)
        min_blur_laplacian: float = None,   # Laplacian variance below which frame is motion-blurred (settings.MIN_BLUR_LAPLACIAN)
        min_detector_conf: float = 0.60,    # Minimum MTCNN detection confidence (allows fast-moving mobile faces)
        min_pixel_std: float = 12.0,        # Minimum standard deviation to reject solid / washed out crops
        min_aspect_ratio: float = 0.55,     # Discard extreme profile / clipping slices
        max_aspect_ratio: float = 1.85,
    ):
        self.min_face_dim = settings.MIN_FACE_SIZE if min_face_dim is None else min_face_dim
        self.min_blur_laplacian = settings.MIN_BLUR_LAPLACIAN if min_blur_laplacian is None else min_blur_laplacian
        self.min_detector_conf = min_detector_conf
        self.min_pixel_std = min_pixel_std
        self.min_aspect_ratio = min_aspect_ratio
        self.max_aspect_ratio = max_aspect_ratio

    def assess(
        self,
        raw_face_crop: np.ndarray,
        original_box: List[float],
        detector_prob: float,
    ) -> QualityAssessment:
        """
        Assess face crop quality.

        Args:
            raw_face_crop: [H, W, 3] uint8 RGB or [H, W] grayscale array
            original_box: [x1, y1, x2, y2] bounding box coordinates in original frame
            detector_prob: Confidence probability from MTCNN detector
        """
        rejection_reasons = []

        # 1. Bounding box dimensions in original frame
        x1, y1, x2, y2 = original_box
        bw = max(1.0, float(x2 - x1))
        bh = max(1.0, float(y2 - y1))
        aspect = bw / bh

        if bw < self.min_face_dim or bh < self.min_face_dim:
            rejection_reasons.append(
                f"Face too small ({int(bw)}x{int(bh)}px < {self.min_face_dim}px threshold)"
            )

        if aspect < self.min_aspect_ratio or aspect > self.max_aspect_ratio:
            rejection_reasons.append(
                f"Abnormal face aspect ratio ({aspect:.2f})"
            )

        # 2. Detector confidence
        if detector_prob < self.min_detector_conf:
            rejection_reasons.append(
                f"Low detector confidence ({detector_prob:.2f} < {self.min_detector_conf:.2f})"
            )

        # 3. Grayscale conversion for blur and texture variance
        if len(raw_face_crop.shape) == 3:
            gray = cv2.cvtColor(raw_face_crop, cv2.COLOR_RGB2GRAY)
        else:
            gray = raw_face_crop

        # 4. Focus Sharpness / Blur Estimation via Laplacian Variance
        # Real camera faces in focus have laplacian_var > 90.
        # Heavy compression or motion blur drops it below 65.
        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        if laplacian_var < self.min_blur_laplacian:
            rejection_reasons.append(
                f"Heavy motion blur / low focus sharpness (Laplacian variance {laplacian_var:.1f} < {self.min_blur_laplacian:.1f})"
            )

        # 5. Pixel Variance / Texture Check (detects solid occlusion, overexposure, extreme dark)
        pixel_std = float(np.std(gray))
        if pixel_std < self.min_pixel_std:
            rejection_reasons.append(
                f"Insufficient facial texture (contrast std {pixel_std:.1f} < {self.min_pixel_std:.1f})"
            )

        # 6. Compute Continuous Quality Score [0.0, 1.0]
        # Combines size ratio, sharpness, and texture richness
        size_factor = np.clip((min(bw, bh) - 60.0) / 140.0, 0.0, 1.0)
        blur_factor = np.clip((laplacian_var - self.min_blur_laplacian) / 120.0, 0.0, 1.0)
        conf_factor = np.clip((detector_prob - 0.70) / 0.28, 0.0, 1.0)

        quality_score = float(0.40 * blur_factor + 0.35 * size_factor + 0.25 * conf_factor)
        quality_score = round(float(np.clip(quality_score, 0.0, 1.0)), 3)

        is_valid = len(rejection_reasons) == 0

        return QualityAssessment(
            is_valid=is_valid,
            quality_score=quality_score,
            blur_score=round(laplacian_var, 2),
            face_width=int(round(bw)),
            face_height=int(round(bh)),
            aspect_ratio=round(aspect, 3),
            detector_confidence=round(detector_prob, 3),
            rejection_reasons=rejection_reasons,
        )


# Global singleton
_quality_gate: Optional[FaceQualityGate] = None


def get_quality_gate() -> FaceQualityGate:
    global _quality_gate
    if _quality_gate is None:
        _quality_gate = FaceQualityGate()
    return _quality_gate
