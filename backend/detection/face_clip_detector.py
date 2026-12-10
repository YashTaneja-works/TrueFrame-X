"""
face_clip_detector.py — Face-deepfake classifier: CLIP ViT encoder with fine-tuned LayerNorms + linear head.

Trained by training/train_face_ft.py on identity-clean FF++ / DFDC / FakeAVCeleb-like splits. Input: the same face crops
the EfficientNet branch gets (face_detector.crop_face), any size; resized to 224 here.

predict() returns raw probabilities. to_cnn_scale() maps them onto the scale the rest of the pipeline is calibrated on:
the model's threshold (settings.FACE_CLIP_THR, else the checkpoint's val 5%-FPR value) lands on settings.DETECTION_THRESHOLD,
so the existing REAL / UNCERTAIN / DEEPFAKE decision logic and the video thresholds keep their meaning.
"""

from pathlib import Path
from typing import List, Optional

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from loguru import logger

from config import settings

DEFAULT_CKPT = Path(__file__).resolve().parent.parent / "models" / settings.FACE_CLIP_CKPT
CLIP_MEAN = np.array((0.48145466, 0.4578275, 0.40821073), np.float32)
CLIP_STD = np.array((0.26862954, 0.26130258, 0.27577711), np.float32)


class _FaceCLIP(nn.Module):
    def __init__(self, clip_name: str, pretrained: str):
        super().__init__()
        import open_clip
        model, _, _ = open_clip.create_model_and_transforms(clip_name, pretrained=pretrained)
        self.visual = model.visual
        del model
        self.head = nn.Linear(self.visual.output_dim, 1)

    def forward(self, x):
        f = self.visual(x)
        f = f / f.norm(dim=-1, keepdim=True)
        return self.head(f).squeeze(-1)


class FaceCLIPDetector:
    def __init__(self, ckpt_path: Optional[str] = None):
        self.ckpt_path = Path(ckpt_path) if ckpt_path else DEFAULT_CKPT
        self.device = "cuda" if torch.cuda.is_available() and settings.DEVICE in ("cuda", "auto") else "cpu"
        self.model: Optional[_FaceCLIP] = None
        self.thr = 0.5
        self.meta: dict = {}
        self.is_loaded = False
        self._load()

    def _load(self):
        if not self.ckpt_path.exists():
            logger.warning(f"Face CLIP model not found at {self.ckpt_path}; using the EfficientNet face score.")
            return
        try:
            ck = torch.load(self.ckpt_path, map_location="cpu", weights_only=False)
            m = _FaceCLIP(ck["clip_model_name"], ck["clip_pretrained"])
            m.load_state_dict(ck["ln_head_state"], strict=False)
            self.model = m.to(self.device).eval()
            if self.device == "cuda":
                self.model.half()
            self.thr = float(settings.FACE_CLIP_THR or ck.get("thr", 0.5))
            self.meta = {k: ck.get(k) for k in ("clip_model_name", "metrics", "timestamp")}
            self.is_loaded = True
            logger.info(f"Face CLIP detector loaded ({ck['clip_model_name']}, thr={self.thr:.3f}) on {self.device}")
        except Exception as e:
            logger.error(f"Failed to load face CLIP model: {e}")

    def _tensor(self, img: Image.Image) -> torch.Tensor:
        if not isinstance(img, Image.Image):
            img = Image.fromarray(np.asarray(img))
        a = np.asarray(img.convert("RGB").resize((224, 224), Image.BICUBIC), np.float32) / 255.0
        a = (a - CLIP_MEAN) / CLIP_STD
        return torch.from_numpy(a.transpose(2, 0, 1).copy())

    @torch.no_grad()
    def predict(self, crops: List[Image.Image], tta: Optional[bool] = None) -> List[float]:
        """Raw fake probabilities. tta=True averages each crop with its horizontal mirror (default: settings.FACE_TTA)."""
        if not self.is_loaded or not crops:
            return []
        x = torch.stack([self._tensor(c) for c in crops]).to(self.device)
        if self.device == "cuda":
            x = x.half()
        p = torch.sigmoid(self.model(x).float())
        if settings.FACE_TTA if tta is None else tta:
            p = (p + torch.sigmoid(self.model(x.flip(-1)).float())) / 2
        return p.cpu().numpy().tolist()

    def to_cnn_scale(self, p: float) -> float:
        """Monotone piecewise-linear map: [0, thr] -> [0, T], [thr, 1] -> [T, 1] with T = DETECTION_THRESHOLD."""
        t, T = min(max(self.thr, 1e-3), 0.999), settings.DETECTION_THRESHOLD
        return float(T * p / t) if p < t else float(T + (1.0 - T) * (p - t) / (1.0 - t))


_instance: Optional[FaceCLIPDetector] = None


def get_face_clip_detector() -> FaceCLIPDetector:
    global _instance
    if _instance is None:
        _instance = FaceCLIPDetector()
    return _instance
