"""
frequency_analyzer.py — 2D-FFT frequency domain analysis for AI deepfake detection.

Detects high-frequency spectral artifacts, periodic checkerboard patterns,
and deviations from natural 1/f power-law decay left behind by:
  - Generative Adversarial Networks (GANs, StyleGAN)
  - Latent Diffusion Models (Stable Diffusion, Midjourney, DALL-E)
  - Transposed convolution upsampling layers

References:
  - Durall et al., "Watch your Up-Convolution: CNN Based Generative Deepfake Detection," CVPR 2020.
  - Frank et al., "Leveraging Frequency Analysis for Deep Fake Image Recognition," ICML 2020.
  - Dzanic et al., "Fourier Spectrum Discrepancies in Deep Network Generated Images," NeurIPS 2020.
"""

import numpy as np
import cv2
from PIL import Image
from typing import Optional, Tuple
from loguru import logger


class FrequencyDomainAnalyzer:
    """
    Analyzes 2D Discrete Fourier Transform (2D-FFT) spectral characteristics
    of facial regions to identify synthetic generation signatures.
    """

    def __init__(self, target_size: int = 224):
        self.target_size = target_size

    def _compute_radial_profile(self, magnitude_spectrum: np.ndarray) -> np.ndarray:
        """
        Compute the radially averaged power spectrum profile (azimuthal integration).
        """
        h, w = magnitude_spectrum.shape
        center_y, center_x = h // 2, w // 2
        y, x = np.ogrid[:h, :w]
        r = np.hypot(x - center_x, y - center_y).astype(int)
        max_r = min(center_x, center_y)

        radial_profile = np.zeros(max_r, dtype=np.float32)
        for radius in range(max_r):
            mask = (r == radius)
            if mask.any():
                radial_profile[radius] = magnitude_spectrum[mask].mean()

        return radial_profile

    def analyze(self, image_np: np.ndarray) -> Tuple[float, dict]:
        """
        Analyze an image (RGB numpy array [H, W, 3] or grayscale [H, W]).

        Returns:
            frequency_score: float in [0.0, 1.0] (higher = more likely AI-generated)
            metrics: dict with diagnostic spectral indicators
        """
        try:
            # Ensure 2D grayscale at standardized dimension
            if len(image_np.shape) == 3:
                gray = cv2.cvtColor(image_np, cv2.COLOR_RGB2GRAY)
            else:
                gray = image_np

            if gray.shape[0] != self.target_size or gray.shape[1] != self.target_size:
                gray = cv2.resize(gray, (self.target_size, self.target_size), interpolation=cv2.INTER_AREA)

            # Apply Hann window to reduce boundary discontinuity leakage in FFT
            h, w = gray.shape
            window_y = np.hanning(h)
            window_x = np.hanning(w)
            window_2d = np.outer(window_y, window_x)
            windowed_gray = (gray.astype(np.float32) - 128.0) * window_2d

            # 2D Fast Fourier Transform
            f = np.fft.fft2(windowed_gray)
            fshift = np.fft.fftshift(f)
            magnitude = np.log(np.abs(fshift) + 1e-7)

            # Radially averaged power spectrum
            radial_profile = self._compute_radial_profile(magnitude)
            if len(radial_profile) < 10:
                return 0.2, {"error": "Profile too short"}

            # Ignore DC component and very low frequencies (first 3 radii)
            clean_profile = radial_profile[3:]
            n_points = len(clean_profile)

            # ── Metric 1: Deviation from natural 1/f power-law decay ─────────
            # Natural camera photos have a monotonic log-linear decay with low residual
            x_axis = np.arange(1, n_points + 1)
            log_x = np.log(x_axis)
            coeffs = np.polyfit(log_x, clean_profile, 1)
            fitted = np.polyval(coeffs, log_x)
            spectral_residual = float(np.mean((clean_profile - fitted) ** 2))

            # ── Metric 2: High-frequency ripple & periodic checkerboard spikes ─
            # Upsampling layers introduce periodic oscillations in high frequencies
            high_freq_start = int(n_points * 0.55)
            high_freq_part = clean_profile[high_freq_start:]
            diffs = np.diff(high_freq_part)
            high_freq_ripple = float(np.std(diffs)) if len(diffs) > 0 else 0.0

            # ── Metric 3: High-to-Low frequency energy distribution ──────────
            low_freq_energy = float(np.mean(clean_profile[:high_freq_start])) if high_freq_start > 0 else 1.0
            high_freq_energy = float(np.mean(high_freq_part)) if len(high_freq_part) > 0 else 0.0
            energy_ratio = float(high_freq_energy / (abs(low_freq_energy) + 1e-6))

            # ── Metric 4: 2D Quadrant Checkerboard Peak Detection ─────────────
            # Generative models often have isolated spectral peaks in mid-to-high diagonal quadrants
            center_y, center_x = h // 2, w // 2
            # Mask out central DC region
            mask_mag = magnitude.copy()
            cv2.circle(mask_mag, (center_x, center_y), int(min(center_x, center_y) * 0.25), 0, -1)
            q_mean = float(np.mean(mask_mag))
            q_std = float(np.std(mask_mag))
            peak_count = int(np.sum(mask_mag > (q_mean + 3.2 * q_std)))

            # Calibrate synthetic anomaly probability score
            # Natural images have residual < 0.02, ripple < 0.08, few isolated peaks
            res_score = np.clip((spectral_residual - 0.012) / 0.08, 0.0, 1.0)
            ripple_score = np.clip((high_freq_ripple - 0.04) / 0.12, 0.0, 1.0)
            peak_score = np.clip(peak_count / 15.0, 0.0, 1.0)

            # Weighted frequency anomaly score
            raw_score = 0.45 * res_score + 0.35 * ripple_score + 0.20 * peak_score
            frequency_score = float(np.clip(raw_score, 0.02, 0.98))

            metrics = {
                "spectral_residual": round(spectral_residual, 5),
                "high_freq_ripple": round(high_freq_ripple, 5),
                "energy_ratio": round(energy_ratio, 4),
                "checkerboard_peaks": peak_count,
                "frequency_score": round(frequency_score, 4),
            }

            return frequency_score, metrics

        except Exception as e:
            logger.warning(f"FrequencyDomainAnalyzer failed: {e}")
            return 0.15, {"error": str(e)}


# Global singleton
_frequency_analyzer: Optional[FrequencyDomainAnalyzer] = None


def get_frequency_analyzer() -> FrequencyDomainAnalyzer:
    global _frequency_analyzer
    if _frequency_analyzer is None:
        _frequency_analyzer = FrequencyDomainAnalyzer()
    return _frequency_analyzer
