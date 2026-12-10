"""
explainability.py — GradCAM visualization for deepfake detection.

Generates heatmaps showing WHICH regions of the face the model
focused on when making its deepfake prediction.
Overlays heatmaps directly on the REAL input frame with forensic reticles.

References:
  - Selvaraju et al., "Grad-CAM: Visual Explanations from Deep Networks,"
    ICCV 2017.
"""

import io
import base64
import numpy as np
import cv2
import torch
import torch.nn.functional as F
from PIL import Image
from typing import Optional, Union, List
from loguru import logger


class GradCAMExplainer:
    """
    Gradient-weighted Class Activation Mapping for EfficientNet-B4.
    Hooks into the last convolutional block to generate spatial heatmaps.
    """

    def __init__(self, model, target_layer_name: str = "backbone.blocks.6"):
        self.model = model
        self.target_layer_name = target_layer_name
        self.gradients = None
        self.activations = None
        self._hooks = []
        self._register_hooks()

    def _find_layer(self, name: str):
        parts = name.split(".")
        module = self.model
        for part in parts:
            module = getattr(module, part, None)
            if module is None:
                return None
        return module

    def _register_hooks(self):
        layer = self._find_layer(self.target_layer_name)
        if layer is None:
            logger.warning(f"GradCAM target layer '{self.target_layer_name}' not found.")
            return

        def forward_hook(module, input, output):
            self.activations = output.detach()

        def backward_hook(module, grad_input, grad_output):
            self.gradients = grad_output[0].detach()

        self._hooks.append(layer.register_forward_hook(forward_hook))
        self._hooks.append(layer.register_full_backward_hook(backward_hook))

    def remove_hooks(self):
        for hook in self._hooks:
            hook.remove()
        self._hooks.clear()

    def generate_heatmap(
        self,
        face_tensor: torch.Tensor,    # [3, 224, 224] or [1, 3, 224, 224]
        class_idx: int = 0,
    ) -> Optional[np.ndarray]:
        """
        Generate GradCAM heatmap for a single face tensor.

        Returns:
            heatmap: numpy array [H, W] in [0, 1] range
        """
        try:
            self.model.eval()

            # Handle both 3D [3, H, W] and 4D [1, 3, H, W] tensors safely
            if face_tensor.dim() == 3:
                face_tensor = face_tensor.unsqueeze(0)
            device = next(self.model.parameters()).device
            face_tensor = face_tensor.to(device).clone().detach().requires_grad_(True)

            # Forward pass
            output = self.model(face_tensor)         # [1, 1]
            self.model.zero_grad()

            # Backward pass
            target = output[:, class_idx]
            target.backward(retain_graph=False)

            if self.gradients is None or self.activations is None:
                return None

            # Pool gradients across channels
            pooled_grads = self.gradients.mean(dim=[0, 2, 3])   # [C]
            activations = self.activations[0].clone()            # [C, H, W]

            # Weight activations by pooled gradients
            for i in range(min(pooled_grads.shape[0], activations.shape[0])):
                activations[i] *= pooled_grads[i]

            # Average across channels and apply ReLU
            heatmap = activations.mean(dim=0).cpu().numpy()      # [H, W]
            heatmap = np.maximum(heatmap, 0)

            # Normalize to [0, 1]
            max_val = heatmap.max()
            if max_val > 0:
                heatmap /= max_val

            return heatmap

        except Exception as e:
            logger.warning(f"GradCAM failed: {e}")
            return None

    def overlay_heatmap_on_frame(
        self,
        original_image: Image.Image,
        heatmap: np.ndarray,
        face_box: List[float],
        alpha: float = 0.50,
        is_deepfake: bool = True,
        confidence: float = 0.0,
    ) -> str:
        """
        Overlay GradCAM heatmap directly onto the REAL input frame.

        Args:
            original_image: PIL Image of the real frame
            heatmap: 2D numpy array [H, W] in [0, 1]
            face_box: [x1, y1, x2, y2]
            alpha: Heatmap blend weight (0.0 - 1.0)
            is_deepfake: Whether prediction is deepfake
            confidence: Confidence probability [0, 1]

        Returns:
            base64 encoded JPEG string
        """
        img_array = np.array(original_image.convert("RGB"))
        frame_h, frame_w = img_array.shape[:2]

        x1 = max(0, int(round(face_box[0])))
        y1 = max(0, int(round(face_box[1])))
        x2 = min(frame_w, int(round(face_box[2])))
        y2 = min(frame_h, int(round(face_box[3])))

        bw = max(1, x2 - x1)
        bh = max(1, y2 - y1)

        # Resize heatmap to match the exact face bounding box dimensions
        hm_resized = cv2.resize(heatmap, (bw, bh), interpolation=cv2.INTER_CUBIC)

        # Apply JET colormap (cold blue = low activation / natural, hot red = high anomaly)
        hm_colored = cv2.applyColorMap((hm_resized * 255).astype(np.uint8), cv2.COLORMAP_JET)
        hm_rgb = cv2.cvtColor(hm_colored, cv2.COLOR_BGR2RGB)

        # Only blend fake-class heatmap when manipulation is detected or suspicious
        if is_deepfake or confidence >= 0.40:
            face_roi = img_array[y1:y2, x1:x2].astype(np.float32)
            blended = (face_roi * (1.0 - alpha) + hm_rgb.astype(np.float32) * alpha).astype(np.uint8)
            img_array[y1:y2, x1:x2] = blended

        # Draw futuristic forensic reticle around the face
        reticle_color = (244, 63, 94) if is_deepfake else (16, 185, 129)  # Crimson or Emerald
        thickness = max(2, int(min(frame_w, frame_h) / 350))
        cv2.rectangle(img_array, (x1, y1), (x2, y2), reticle_color, thickness)

        # Draw corner brackets for tech feel
        corner_len = max(12, int(min(bw, bh) * 0.18))
        # Top-left
        cv2.line(img_array, (x1, y1), (x1 + corner_len, y1), reticle_color, thickness + 2)
        cv2.line(img_array, (x1, y1), (x1, y1 + corner_len), reticle_color, thickness + 2)
        # Top-right
        cv2.line(img_array, (x2, y1), (x2 - corner_len, y1), reticle_color, thickness + 2)
        cv2.line(img_array, (x2, y1), (x2, y1 + corner_len), reticle_color, thickness + 2)
        # Bottom-left
        cv2.line(img_array, (x1, y2), (x1 + corner_len, y2), reticle_color, thickness + 2)
        cv2.line(img_array, (x1, y2), (x1, y2 - corner_len), reticle_color, thickness + 2)
        # Bottom-right
        cv2.line(img_array, (x2, y2), (x2 - corner_len, y2), reticle_color, thickness + 2)
        cv2.line(img_array, (x2, y2), (x2, y2 - corner_len), reticle_color, thickness + 2)

        # Honest label tag
        pct = int(round(confidence * 100))
        if is_deepfake:
            tag_text = f"FORENSIC FOCUS: {pct}% SYNTHETIC ANOMALY"
        elif confidence >= 0.40:
            tag_text = f"FORENSIC FOCUS: {pct}% BORDERLINE EVIDENCE"
        else:
            tag_text = f"VERIFIED: {100 - pct}% AUTHENTIC FACE"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.45, min(frame_w, frame_h) / 1200.0)
        (tw, th), _ = cv2.getTextSize(tag_text, font, font_scale, 1)

        tag_y = max(th + 10, y1 - 8)
        # Tag background
        cv2.rectangle(img_array, (x1, tag_y - th - 6), (x1 + tw + 12, tag_y + 4), (18, 24, 38), -1)
        cv2.rectangle(img_array, (x1, tag_y - th - 6), (x1 + tw + 12, tag_y + 4), reticle_color, 1)
        cv2.putText(img_array, tag_text, (x1 + 6, tag_y - 2), font, font_scale, reticle_color, 1, cv2.LINE_AA)

        # Encode to JPEG
        result_img = Image.fromarray(img_array)
        buffer = io.BytesIO()
        result_img.save(buffer, format="JPEG", quality=90)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def overlay_heatmap(
        self,
        original_image: Image.Image,
        heatmap: np.ndarray,
        alpha: float = 0.45,
    ) -> str:
        """Fallback method to overlay heatmap on arbitrary crop."""
        img_array = np.array(original_image.convert("RGB"))
        h, w = img_array.shape[:2]
        heatmap_resized = cv2.resize(heatmap, (w, h), interpolation=cv2.INTER_CUBIC)

        heatmap_colored = cv2.applyColorMap(
            (heatmap_resized * 255).astype(np.uint8),
            cv2.COLORMAP_JET,
        )
        heatmap_rgb = cv2.cvtColor(heatmap_colored, cv2.COLOR_BGR2RGB)

        overlay = (img_array * (1 - alpha) + heatmap_rgb * alpha).astype(np.uint8)
        result_img = Image.fromarray(overlay)

        buffer = io.BytesIO()
        result_img.save(buffer, format="JPEG", quality=90)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")
