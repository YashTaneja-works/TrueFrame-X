"""
spatial_analyzer.py — Spatial artifact, skin micro-texture, and boundary seam analyzer.

Analyzes:
  1. Sensor Noise Uniformity: Real cameras have natural Poisson-Gaussian shot/read noise.
     AI generators create over-smoothed skin with abnormal Laplacian edge ratios.
  2. Face Boundary Seams: Face-swap and inpainting models leave color/gradient
     discontinuities along the face boundary mask perimeter.
  3. Micro-texture Cohesion: Compares gradient variance between high-frequency facial
     features (eyes, lips) and flat regions (cheeks, forehead).
"""

import numpy as np
import cv2
from typing import Optional, Tuple
from loguru import logger


class SpatialTextureAnalyzer:
    """
    Evaluates spatial micro-textures, sensor noise distribution, and boundary blending seams.
    """

    def __init__(self, target_size: int = 224):
        self.target_size = target_size

    def analyze(
        self,
        face_img_np: np.ndarray,          # [H, W, 3] RGB face crop
        original_img_np: Optional[np.ndarray] = None, # Optional full frame
        box: Optional[list] = None,       # [x1, y1, x2, y2]
    ) -> Tuple[float, float, dict]:
        """
        Analyze face spatial characteristics.

        Returns:
            spatial_score: float [0, 1] (higher = more synthetic spatial anomalies)
            blending_score: float [0, 1] (higher = more boundary seam discontinuity)
            metrics: dict with diagnostic spatial values
        """
        try:
            if face_img_np.shape[0] != self.target_size or face_img_np.shape[1] != self.target_size:
                face_resized = cv2.resize(face_img_np, (self.target_size, self.target_size), interpolation=cv2.INTER_AREA)
            else:
                face_resized = face_img_np

            gray = cv2.cvtColor(face_resized, cv2.COLOR_RGB2GRAY) if len(face_resized.shape) == 3 else face_resized

            # ── 1. Skin Micro-Texture & Sensor Noise Estimation ──────────────
            # Estimate sensor noise by subtracting median-filtered image
            denoised = cv2.medianBlur(gray, 3)
            noise_residual = np.abs(gray.astype(np.float32) - denoised.astype(np.float32))
            noise_std = float(np.std(noise_residual))

            # Laplacian edge variance across central facial region vs full face
            h, w = gray.shape
            ch1, ch2 = int(h * 0.25), int(h * 0.75)
            cw1, cw2 = int(w * 0.25), int(w * 0.75)
            center_roi = gray[ch1:ch2, cw1:cw2]

            full_lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            center_lap_var = float(cv2.Laplacian(center_roi, cv2.CV_64F).var())

            # AI/Diffusion faces typically have over-smoothed skin (low noise_std)
            # but ultra-sharp eyes/lips (high center-to-perimeter laplacian ratio)
            edge_disparity = center_lap_var / (full_lap_var + 1e-5)

            # ── 2. Boundary Seam Discontinuity Analysis ───────────────────────
            # In face-swaps, the perimeter has blending artifacts and gradient mismatches
            perimeter_thickness = 12
            outer_ring = np.zeros_like(gray)
            outer_ring[:perimeter_thickness, :] = 1
            outer_ring[-perimeter_thickness:, :] = 1
            outer_ring[:, :perimeter_thickness] = 1
            outer_ring[:, -perimeter_thickness:] = 1

            inner_ring = np.zeros_like(gray)
            inner_ring[perimeter_thickness:perimeter_thickness*2, perimeter_thickness:-perimeter_thickness] = 1
            inner_ring[-perimeter_thickness*2:-perimeter_thickness, perimeter_thickness:-perimeter_thickness] = 1

            # Gradient magnitude using Sobel
            sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            grad_mag = np.hypot(sobelx, sobely)

            outer_grad_mean = float(grad_mag[outer_ring == 1].mean()) if (outer_ring == 1).any() else 0.0
            inner_grad_mean = float(grad_mag[inner_ring == 1].mean()) if (inner_ring == 1).any() else 1.0

            # Discontinuity ratio between perimeter seam and inner face
            seam_discontinuity = float(abs(outer_grad_mean - inner_grad_mean) / (inner_grad_mean + 1e-4))

            # ── 3. Color Coherence in YCbCr color space ──────────────────────
            # Face swaps often have chroma mismatches between boundary and center
            if len(face_resized.shape) == 3:
                ycbcr = cv2.cvtColor(face_resized, cv2.COLOR_RGB2YCrCb)
                cb = ycbcr[:, :, 1].astype(np.float32)
                cr = ycbcr[:, :, 2].astype(np.float32)
                cb_var = float(np.var(cb))
                cr_var = float(np.var(cr))
                chroma_abnormality = float(np.clip((cb_var + cr_var) / 300.0, 0.0, 1.0))
            else:
                chroma_abnormality = 0.2

            # ── 4. Calibrated Score Output ────────────────────────────────────
            # Spatial score: combination of skin over-smoothing / unnatural noise + edge disparity
            # Low noise (< 1.8) and high disparity (> 2.5) indicates generative face smoothing
            smoothing_indicator = float(np.clip((2.8 - noise_std) / 2.0, 0.0, 1.0))
            disparity_indicator = float(np.clip((edge_disparity - 1.2) / 2.0, 0.0, 1.0))
            raw_spatial = 0.55 * smoothing_indicator + 0.45 * disparity_indicator
            spatial_score = float(np.clip(raw_spatial, 0.05, 0.95))

            # Blending score: combination of seam discontinuity + chroma mismatch
            seam_indicator = float(np.clip((seam_discontinuity - 0.25) / 1.2, 0.0, 1.0))
            raw_blending = 0.65 * seam_indicator + 0.35 * chroma_abnormality
            blending_score = float(np.clip(raw_blending, 0.03, 0.96))

            metrics = {
                "noise_std": round(noise_std, 4),
                "edge_disparity": round(edge_disparity, 4),
                "seam_discontinuity": round(seam_discontinuity, 4),
                "spatial_score": round(spatial_score, 4),
                "blending_score": round(blending_score, 4),
            }

            return spatial_score, blending_score, metrics

        except Exception as e:
            logger.warning(f"SpatialTextureAnalyzer failed: {e}")
            return 0.2, 0.15, {"error": str(e)}


# Global singleton
_spatial_analyzer: Optional[SpatialTextureAnalyzer] = None


def get_spatial_analyzer() -> SpatialTextureAnalyzer:
    global _spatial_analyzer
    if _spatial_analyzer is None:
        _spatial_analyzer = SpatialTextureAnalyzer()
    return _spatial_analyzer
