"""
ai_frame_detector.py — Whole-frame "is this video AI-generated?" branch.

Unlike generated_detector.py (face crops only), this looks at the video viewport of the whole frame, so it
also works for fully synthetic reels (Sora/Veo/Kling style) that have no face or a face that is not swapped.
Frozen CLIP image encoder + a linear probe trained by training/train_ai_probe.py.

viewport_crop() is shared with training so the probe sees the same region at train and inference time
(it drops the status bar, the right-hand action column and the caption area of the Instagram/Shorts UI).
"""

from pathlib import Path
from typing import Optional

import numpy as np
import torch
from PIL import Image
from loguru import logger

from config import settings

# Fractions of the frame: x0, y0, x1, y1
VIEWPORT = (0.02, 0.12, 0.80, 0.78)

DEFAULT_PROBE = Path(__file__).resolve().parent.parent / "models" / "ai_frame_probe_v2_kahani.joblib"   # prev. production: ai_frame_probe_v1.joblib (backup in models/backup/)


def normalize_res(image: Image.Image, short_side: int) -> Image.Image:
    """Same resolution normalisation as training/train_ai_probe.py (so scale is not a shortcut)."""
    if not short_side:
        return image
    w, h = image.size
    s = short_side / min(w, h)
    return image.resize((max(2, round(w * s)), max(2, round(h * s))), Image.LANCZOS)


def viewport_crop(image: Image.Image) -> Image.Image:
    w, h = image.size
    x0, y0, x1, y1 = VIEWPORT
    return image.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))


class AIFrameDetector:
    def __init__(self, probe_path: Optional[str] = None):
        self.probe_path = Path(probe_path) if probe_path else DEFAULT_PROBE
        self.device = "cuda" if torch.cuda.is_available() and settings.DEVICE in ("cuda", "auto") else "cpu"
        self.clip_model = None
        self.preprocess = None
        self.probe = None
        self.meta: dict = {}
        self.is_loaded = False
        self._load()

    def _load(self):
        if not self.probe_path.exists():
            logger.warning(f"AI-frame probe not found at {self.probe_path}; whole-frame AI branch disabled.")
            return
        try:
            import joblib
            import open_clip
            data = joblib.load(self.probe_path)
            self.probe = data["model"]
            self.meta = {k: v for k, v in data.items() if k != "model"}
            name = self.meta.get("clip_model_name", "ViT-B-16")
            pretrained = self.meta.get("clip_pretrained", "openai")
            model, _, preprocess = open_clip.create_model_and_transforms(name, pretrained=pretrained)
            self.clip_model = model.eval().to(self.device)
            self.preprocess = preprocess
            self.is_loaded = True
            logger.info(f"AI-frame probe loaded ({name}/{pretrained}) | val: {self.meta.get('val_metrics')}")
        except Exception as e:
            logger.error(f"Failed to load AI-frame detector: {e}")

    @torch.no_grad()
    def predict(self, image: Image.Image) -> Optional[float]:
        """Probability that the frame is AI-generated, or None if the branch is unavailable."""
        if not self.is_loaded:
            return None
        try:
            img = normalize_res(image.convert("RGB"), int(self.meta.get("normalize", 0) or 0))
            x = self.preprocess(viewport_crop(img)).unsqueeze(0).to(self.device)
            f = self.clip_model.encode_image(x)
            f = (f / f.norm(dim=-1, keepdim=True)).float().cpu().numpy()
            return float(self.probe.predict_proba(f)[0, 1])
        except Exception as e:
            logger.warning(f"AI-frame prediction failed: {e}")
            return None


_detector: Optional[AIFrameDetector] = None


def get_ai_frame_detector() -> AIFrameDetector:
    global _detector
    if _detector is None:
        _detector = AIFrameDetector()
    return _detector
