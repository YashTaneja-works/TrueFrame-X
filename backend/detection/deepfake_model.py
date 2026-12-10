"""
deepfake_model.py — EfficientNet-B4 deepfake classifier.

Architecture:
  - Backbone: EfficientNet-B4 (pretrained on ImageNet via timm)
  - Head: Dropout(0.3) → Linear(1792 → 1) → Sigmoid
  - Fine-tuned on Celeb-DF v2 dataset

References:
  - Tan & Le, "EfficientNet: Rethinking Model Scaling for CNNs," ICML 2019.
  - Li et al., "Celeb-DF: A Large-Scale Challenging Dataset for DeepFake
    Forensics," CVPR 2020.
"""

import os
import torch
import torch.nn as nn
import timm
from pathlib import Path
from typing import Optional
from loguru import logger

from config import settings, get_device


class EfficientNetDeepfakeClassifier(nn.Module):
    """
    Binary deepfake classifier based on EfficientNet-B4.

    Input:  Batch of normalized face tensors [N, 3, 224, 224]
    Output: Deepfake probability [N, 1] in range [0, 1]
             > 0.5 → DEEPFAKE
             ≤ 0.5 → REAL
    """

    def __init__(self, pretrained: bool = True, dropout: float = 0.3):
        super().__init__()

        # Load EfficientNet-B4 backbone with ImageNet pretrained weights
        self.backbone = timm.create_model(
            "efficientnet_b4",
            pretrained=pretrained,
            num_classes=0,          # Remove original classifier head
        )
        feature_dim = self.backbone.num_features  # 1792 for EfficientNet-B4

        # Custom binary classification head
        self.classifier = nn.Sequential(
            nn.Dropout(p=dropout),
            nn.Linear(feature_dim, 512),
            nn.ReLU(inplace=True),
            nn.Dropout(p=dropout / 2),
            nn.Linear(512, 1),
            nn.Sigmoid(),
        )

        logger.debug(
            f"EfficientNetDeepfakeClassifier initialized "
            f"(backbone features: {feature_dim})"
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.
        Args:
            x: [N, 3, 224, 224] normalized face tensors
        Returns:
            [N, 1] sigmoid probabilities (deepfake probability)
        """
        features = self.backbone(x)     # [N, 1792]
        logits = self.classifier(features)  # [N, 1]
        return logits

    def predict_proba(self, x: torch.Tensor) -> torch.Tensor:
        """Convenience method — returns probability as [N] tensor."""
        with torch.no_grad():
            return self.forward(x).squeeze(1)


# ── Model Manager ─────────────────────────────────────────────────────────────
class ModelManager:
    """
    Singleton manager for the deepfake classification model.
    Handles loading, inference, and device management.
    """

    def __init__(self):
        self.device = torch.device(get_device())
        self.model: Optional[EfficientNetDeepfakeClassifier] = None
        self.model_path = Path(settings.MODEL_PATH)
        self.is_loaded = False

    def load(self) -> bool:
        """
        Load the fine-tuned model from disk.
        Falls back to ImageNet-pretrained weights if no checkpoint exists.
        Returns True if model loaded successfully.
        """
        try:
            has_checkpoint = self.model_path.exists()
            self.model = EfficientNetDeepfakeClassifier(pretrained=not has_checkpoint)

            if has_checkpoint:
                logger.info(f"Loading fine-tuned model from {self.model_path}")
                checkpoint = torch.load(
                    self.model_path,
                    map_location=self.device,
                    weights_only=True,
                )
                # Handle both raw state_dict and checkpoint dicts
                state_dict = checkpoint.get("model_state_dict", checkpoint)
                self.model.load_state_dict(state_dict, strict=True)
                epoch = checkpoint.get("epoch", "?")
                val_acc = checkpoint.get("val_accuracy", "?")
                logger.info(
                    f"Model loaded ✓ | Epoch: {epoch} | Val Acc: {val_acc}"
                )
            else:
                logger.warning(
                    f"No fine-tuned model found at {self.model_path}. "
                    "Using ImageNet pretrained weights (reduced accuracy). "
                    "Run training/train.py to fine-tune on Celeb-DF v2."
                )

            self.model = self.model.to(self.device)
            self.model.eval()
            self.is_loaded = True
            logger.info(
                f"Model ready on {self.device} "
                f"({'CUDA' if self.device.type == 'cuda' else 'CPU'})"
            )
            return True

        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False

    @torch.no_grad()
    def predict(self, face_tensors: torch.Tensor) -> tuple[list[float], list[str]]:
        """
        Run inference on a batch of face tensors.

        Args:
            face_tensors: [N, 3, 224, 224] tensor on any device

        Returns:
            confidences: list of floats (deepfake probability per face)
            labels: list of "DEEPFAKE" | "REAL"
        """
        if not self.is_loaded:
            logger.info("Model not yet loaded; auto-loading...")
            success = self.load()
            if not success:
                raise RuntimeError("Failed to load model weights.")

        face_tensors = face_tensors.to(self.device, dtype=torch.float32)

        # Use AMP for faster inference on GPU
        if self.device.type == "cuda":
            with torch.amp.autocast("cuda"):
                probs = self.model.predict_proba(face_tensors)
        else:
            probs = self.model.predict_proba(face_tensors)

        confidences = probs.cpu().numpy().tolist()
        labels = [
            "DEEPFAKE" if c >= settings.DETECTION_THRESHOLD else "REAL"
            for c in confidences
        ]
        return confidences, labels


# ── Global singleton ───────────────────────────────────────────────────────────
_model_manager: Optional[ModelManager] = None


def get_model_manager() -> ModelManager:
    global _model_manager
    if _model_manager is None:
        _model_manager = ModelManager()
    return _model_manager
