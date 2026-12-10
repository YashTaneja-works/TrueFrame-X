"""
generated_detector.py — Universal AI-Generated / Diffusion Face Branch (v1.1).

Detects fully synthetic and diffusion-generated faces using frozen open_clip ViT-B-16
feature representations coupled with a compression-invariant logistic probe.

Solves the task mismatch where face-swap detectors fail on full generative media.
Reference: TrueFrame-X Final Causes & Fixes Plan (R1, Snippet 4)
"""

import os
from pathlib import Path
from typing import Optional, Tuple, Union, List
import numpy as np
import torch
from PIL import Image
import open_clip
import joblib
from loguru import logger

from config import settings


class GeneratedFaceDetector:
    """
    4th Modality Branch: Universal AI-Generated & Synthetic Face Detector.
    Leverages frozen CLIP ViT-B-16 vision transformer embeddings.
    """

    def __init__(self, model_path: Optional[str] = None):
        self.device = "cuda" if torch.cuda.is_available() and settings.DEVICE in ("cuda", "auto") else "cpu"
        self.model_path = model_path or os.path.join(
            Path(__file__).resolve().parent.parent, "models", "generated_branch_v1.joblib"
        )
        self.clip_model = None
        self.preprocess = None
        self.probe = None
        self.is_loaded = False
        self._load()

    def _load(self):
        try:
            logger.info(f"Loading CLIP ViT-B-16 for AI-generated detection branch on {self.device}...")
            model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-16", pretrained="openai")
            self.clip_model = model.eval().to(self.device)
            self.preprocess = preprocess

            if os.path.exists(self.model_path):
                data = joblib.load(self.model_path)
                self.probe = data["model"] if isinstance(data, dict) else data
                logger.info(f"Loaded trained Generated Branch probe from {self.model_path} ✓")
                self.is_loaded = True
            else:
                logger.warning(f"Probe weights not found at {self.model_path}. Generated branch disabled.")
                self.is_loaded = False

        except Exception as e:
            logger.error(f"Failed to initialize GeneratedFaceDetector: {e}")
            self.is_loaded = False

    def predict_face(self, face_image: Union[Image.Image, np.ndarray]) -> Tuple[float, dict]:
        """
        Analyze a single face crop for generative / diffusion AI synthesis.

        Returns:
            ai_score: float in [0.0, 1.0] representing synthetic manipulation probability.
            meta: dict with branch metadata.
        """
        if not self.is_loaded or self.clip_model is None or self.probe is None:
            return 0.0, {"available": False, "reason": "model_not_loaded"}

        try:
            if isinstance(face_image, np.ndarray):
                face_image = Image.fromarray(face_image)

            img_rgb = face_image.convert("RGB")
            tensor = self.preprocess(img_rgb).unsqueeze(0).to(self.device)

            with torch.no_grad():
                feats = self.clip_model.encode_image(tensor)
                feats = feats / feats.norm(dim=-1, keepdim=True)
                feats_np = feats.cpu().numpy()

            probs = self.probe.predict_proba(feats_np)[0]
            # Probe classes: 0 = REAL, 1 = AI-GENERATED
            ai_score = float(probs[1])

            return round(ai_score, 4), {
                "available": True,
                "ai_score": ai_score,
                "real_score": float(probs[0]),
                "branch": "generated_clip",
            }

        except Exception as e:
            logger.warning(f"Generated face detection failed: {e}")
            return 0.0, {"available": False, "error": str(e)}

    def predict_batch(self, face_images: List[Union[Image.Image, np.ndarray]]) -> List[float]:
        """Run batch inference for multiple face crops."""
        if not self.is_loaded or not face_images:
            return [0.0] * len(face_images)

        try:
            tensors = []
            for img in face_images:
                if isinstance(img, np.ndarray):
                    img = Image.fromarray(img)
                tensors.append(self.preprocess(img.convert("RGB")))

            batch_tensor = torch.stack(tensors).to(self.device)

            with torch.no_grad():
                feats = self.clip_model.encode_image(batch_tensor)
                feats = feats / feats.norm(dim=-1, keepdim=True)
                feats_np = feats.cpu().numpy()

            probs = self.probe.predict_proba(feats_np)[:, 1]
            return [round(float(p), 4) for p in probs]

        except Exception as e:
            logger.warning(f"Batch generated prediction failed: {e}")
            return [0.0] * len(face_images)


# Global singleton
_generated_detector: Optional[GeneratedFaceDetector] = None


def get_generated_detector() -> GeneratedFaceDetector:
    global _generated_detector
    if _generated_detector is None:
        _generated_detector = GeneratedFaceDetector()
    return _generated_detector
