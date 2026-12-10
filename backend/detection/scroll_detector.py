"""
scroll_detector.py — Multi-Signal Vision & UI Scroll Detector for Short-Form Video (Reels & Shorts).

Implements the multi-signal detection and session state machine specified in
Scroll_Triggered_Reel_Analysis_Feature_Plan-1.docx:

Signals:
  1. Global Vertical Shift (Phase correlation & row-profile cross-correlation)
  2. Stillness After Motion (Wait ~350ms of stillness to ensure reel is settled)
  3. Perceptual dHash (Difference Hash of central video area to confirm distinct video content)
  4. UI Anchor Stability (Right action column + bottom caption Canny edge stability)
  5. Accessibility Scroll Hint (Optional event from mobile service)

State Machine:
  IDLE -> SWIPING -> SETTLING -> ANALYZING -> DONE
"""

import time
import cv2
import numpy as np
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Dict
from loguru import logger

from config import settings


class ScrollState(str, Enum):
    IDLE = "IDLE"
    SWIPING = "SWIPING"
    SETTLING = "SETTLING"
    ANALYZING = "ANALYZING"
    DONE = "DONE"


@dataclass
class ScrollConfig:
    swipe_shift_threshold: float = 0.12        # Fraction of frame height (12%)
    still_shift_threshold: float = 0.02        # Less than 2% movement considered still
    settle_time_ms: float = 350.0              # 350 ms stillness required to confirm settle
    hash_distance_threshold: int = 16          # 64-bit dHash Hamming distance >= 16 indicates new content
    ui_stability_threshold: float = 0.35       # Canny edge correlation threshold
    min_valid_frames: int = 4                  # Minimum clear frames for confident verdict
    max_wait_seconds: float = 7.0              # Timeout to mark UNCERTAIN if insufficient frames


@dataclass
class FinalizedReelResult:
    reel_index: int
    verdict: str                               # "REAL" | "DEEPFAKE" | "UNCERTAIN" | "NO_FACE"
    confidence: float                          # Calibrated robust aggregate [0.0, 1.0]
    fake_frame_ratio: float
    total_frames_collected: int
    valid_frames_analyzed: int
    notes: str
    notification_title: str
    notification_body: str
    notification_level: str                    # "ALERT" | "INFO" | "SILENT"
    haptic_vibration: bool = False
    fake_type: Optional[str] = None            # DEEPFAKE verdicts only: FACE_DEEPFAKE | AI_GENERATED | BOTH


class VisionScrollDetector:
    """
    Vision-based scroll detector that tracks vertical shift, perceptual content hashes,
    and platform UI edge anchors.
    """

    def __init__(self, config: Optional[ScrollConfig] = None):
        self.config = config or ScrollConfig()

    def estimate_vertical_shift(
        self, prev_gray: np.ndarray, curr_gray: np.ndarray
    ) -> Tuple[float, float]:
        """
        Estimate normalized vertical shift between consecutive frames.
        Returns:
            shift_fraction: float [0.0, 1.0] (fraction of frame height)
            correlation_confidence: float [0.0, 1.0]
        """
        try:
            h1, w1 = prev_gray.shape
            h2, w2 = curr_gray.shape

            # Standardize to 180x320 for sub-millisecond calculation
            target_w, target_h = 180, 320
            if (w1, h1) != (target_w, target_h):
                g1 = cv2.resize(prev_gray, (target_w, target_h), interpolation=cv2.INTER_AREA)
            else:
                g1 = prev_gray

            if (w2, h2) != (target_w, target_h):
                g2 = cv2.resize(curr_gray, (target_w, target_h), interpolation=cv2.INTER_AREA)
            else:
                g2 = curr_gray

            # Handle flat / low-texture images (e.g. blank screen, solid color)
            std1 = float(np.std(g1))
            std2 = float(np.std(g2))
            if std1 < 2.0 or std2 < 2.0:
                diff = float(np.mean(np.abs(np.float32(g1) - np.float32(g2))))
                if diff < 10.0:
                    return 0.0, 1.0
                return 0.50, 0.0

            # 1. Full-frame 2D Phase Correlation
            g1_f = np.float32(g1)
            g2_f = np.float32(g2)
            (shift_x, shift_y), response = cv2.phaseCorrelate(g1_f, g2_f)

            shift_frac_full = abs(float(shift_y)) / float(target_h)
            conf_full = float(np.clip(response, 0.0, 1.0))

            # 2. Central Video Viewport ROI (avoids static app chrome / OS navigation bars)
            roi_y1, roi_y2 = int(target_h * 0.12), int(target_h * 0.88)
            roi_x1, roi_x2 = int(target_w * 0.08), int(target_w * 0.82)
            roi_h = float(roi_y2 - roi_y1)

            roi1 = g1_f[roi_y1:roi_y2, roi_x1:roi_x2]
            roi2 = g2_f[roi_y1:roi_y2, roi_x1:roi_x2]
            (roi_sx, roi_sy), roi_resp = cv2.phaseCorrelate(roi1, roi2)

            shift_frac_roi = abs(float(roi_sy)) / roi_h
            conf_roi = float(np.clip(roi_resp, 0.0, 1.0))

            # Take the ROI shift if it shows significant motion with adequate confidence
            if shift_frac_roi >= shift_frac_full and conf_roi >= 0.04:
                return shift_frac_roi, conf_roi

            if conf_full >= 0.04:
                return shift_frac_full, conf_full

            # If both correlation responses are negligible, no reliable motion detected
            return 0.0, 0.0
        except Exception as e:
            logger.debug(f"Vertical shift estimation error: {e}")
            return 0.0, 0.0

    def compute_dhash(self, gray: np.ndarray) -> np.ndarray:
        """
        Compute 64-bit difference hash (dHash) on the central video viewport
        (crops away borders and UI buttons).
        """
        try:
            h, w = gray.shape
            # Focus on central video region (Y: 15% to 75%, X: 10% to 90%)
            roi = gray[int(h * 0.15):int(h * 0.75), int(w * 0.10):int(w * 0.90)]
            resized = cv2.resize(roi, (9, 8), interpolation=cv2.INTER_AREA)
            # Difference between adjacent pixels
            diff = resized[:, 1:] > resized[:, :-1]
            return diff.flatten()
        except Exception:
            return np.zeros(64, dtype=bool)

    def compute_hash_distance(self, hash1: np.ndarray, hash2: np.ndarray) -> int:
        """Hamming distance between two 64-bit hashes."""
        if hash1 is None or hash2 is None:
            return 64
        return int(np.count_nonzero(hash1 != hash2))

    def compute_ui_anchor_stability(
        self, prev_gray: np.ndarray, curr_gray: np.ndarray
    ) -> float:
        """
        Measure Canny edge correlation of right action column and bottom username/caption.
        In-reel jump cuts keep UI anchors static (stability >= 0.45).
        A swipe slides the icons away (stability < 0.35).
        """
        try:
            h1, w1 = prev_gray.shape
            h2, w2 = curr_gray.shape
            if (h1, w1) != (h2, w2):
                g2 = cv2.resize(curr_gray, (w1, h1))
            else:
                g2 = curr_gray
            h, w = prev_gray.shape

            # 1. Right Action Column (X: 82% to 98%, Y: 45% to 92%)
            ui1 = prev_gray[int(h * 0.45):int(h * 0.92), int(w * 0.82):int(w * 0.98)]
            ui2 = g2[int(h * 0.45):int(h * 0.92), int(w * 0.82):int(w * 0.98)]
            e1 = cv2.Canny(ui1, 40, 130)
            e2 = cv2.Canny(ui2, 40, 130)
            u_inter = np.logical_and(e1 > 0, e2 > 0).sum()
            u_union = np.logical_or(e1 > 0, e2 > 0).sum()
            if u_union == 0:
                diff_val = float(np.mean(np.abs(np.float32(ui1) - np.float32(ui2))))
                ui_sim = 1.0 if diff_val < 10.0 else 0.50
            else:
                ui_sim = float(u_inter / u_union)

            # 2. Bottom Metadata / Caption (X: 4% to 70%, Y: 80% to 95%)
            usr1 = prev_gray[int(h * 0.80):int(h * 0.95), int(w * 0.04):int(w * 0.70)]
            usr2 = g2[int(h * 0.80):int(h * 0.95), int(w * 0.04):int(w * 0.70)]
            ue1 = cv2.Canny(usr1, 40, 130)
            ue2 = cv2.Canny(usr2, 40, 130)
            usr_inter = np.logical_and(ue1 > 0, ue2 > 0).sum()
            usr_union = np.logical_or(ue1 > 0, ue2 > 0).sum()
            if usr_union == 0:
                diff_usr = float(np.mean(np.abs(np.float32(usr1) - np.float32(usr2))))
                usr_sim = 1.0 if diff_usr < 10.0 else 0.50
            else:
                usr_sim = float(usr_inter / usr_union)

            return float(0.50 * ui_sim + 0.50 * usr_sim)
        except Exception:
            return 0.50


class ReelSessionManager:
    """
    Manages short-form video sessions for an active stream.
    Executes the Session State Machine:
      IDLE -> SWIPING -> SETTLING -> ANALYZING -> DONE
    """

    def __init__(self, session_id: str, config: Optional[ScrollConfig] = None):
        self.session_id = session_id
        self.config = config or ScrollConfig()
        self.detector = VisionScrollDetector(self.config)

        self.reel_index = 1
        self.state = ScrollState.ANALYZING
        self.still_since: Optional[float] = None
        self.prev_gray: Optional[np.ndarray] = None
        self.prev_hash: Optional[np.ndarray] = None
        self.reel_anchor_hash: Optional[np.ndarray] = None

        self.current_reel_frames: List[Dict] = []
        self.settling_frames: List[Dict] = []
        self.session_start_time = time.perf_counter()

    def update(
        self,
        gray: Optional[np.ndarray],
        confidence: float,
        label: str,
        is_deepfake: bool,
        no_face: bool,
        is_valid: bool = True,
        quality_score: float = 1.0,
        scroll_hint: bool = False,
        now: Optional[float] = None,
        fake_type: Optional[str] = None,
    ) -> Tuple[bool, Optional[FinalizedReelResult], int, int]:
        """
        Process a new frame and update the scroll state machine.

        Returns:
            is_transition: bool (True on the exact frame a new reel settles)
            finalized_reel: Optional[FinalizedReelResult] (Contains aggregate verdict and notifications)
            reel_index: int (Current active reel index)
            frames_count: int (Frames analyzed in current reel)
        """
        now = now or time.perf_counter()
        is_transition = False
        finalized_data: Optional[FinalizedReelResult] = None

        shift_frac = 0.0
        shift_conf = 0.0
        hash_dist = 0
        ui_stability = 0.50
        curr_hash = None

        if gray is not None:
            curr_hash = self.detector.compute_dhash(gray)
            if self.prev_gray is not None:
                shift_frac, shift_conf = self.detector.estimate_vertical_shift(self.prev_gray, gray)
                ui_stability = self.detector.compute_ui_anchor_stability(self.prev_gray, gray)
                if self.reel_anchor_hash is not None:
                    hash_dist = self.detector.compute_hash_distance(self.reel_anchor_hash, curr_hash)

        # Multi-signal motion trigger:
        # A whole-frame vertical shift > 12%, an accessibility scroll event, or significant UI displacement
        is_moving = (
            scroll_hint
            or (shift_frac >= self.config.swipe_shift_threshold and shift_conf >= 0.15)
            or (ui_stability < self.config.ui_stability_threshold and len(self.current_reel_frames) >= 2)
        )
        is_still = (shift_frac < self.config.still_shift_threshold or shift_conf < 0.05) and (ui_stability >= 0.40)

        # ── State Machine Transition Logic ──
        if self.state in [ScrollState.ANALYZING, ScrollState.DONE, ScrollState.IDLE]:
            if is_moving:
                self.state = ScrollState.SWIPING
                self.still_since = None
                self.settling_frames.clear()

        elif self.state == ScrollState.SWIPING:
            if is_still:
                self.still_since = now
                self.state = ScrollState.SETTLING
                self.settling_frames.clear()

        elif self.state == ScrollState.SETTLING:
            if is_moving:
                # Swipe resumed / user made another rapid swipe
                self.state = ScrollState.SWIPING
                self.still_since = None
                self.settling_frames.clear()
            elif self.still_since is not None:
                elapsed_still_ms = (now - self.still_since) * 1000.0
                if elapsed_still_ms >= self.config.settle_time_ms:
                    # Reel has settled! Verify if content hash confirms new video:
                    if hash_dist >= self.config.hash_distance_threshold or self.reel_anchor_hash is None or is_moving:
                        # Confirmed new reel settlement
                        is_transition = True
                        finalized_data = self._finalize_current_reel()
                        self.reel_index += 1
                        self.current_reel_frames = list(self.settling_frames)
                        self.settling_frames.clear()
                        self.reel_anchor_hash = curr_hash.copy() if curr_hash is not None else None
                        self.session_start_time = now
                        self.state = ScrollState.ANALYZING
                    else:
                        # Same video resumed (e.g. slight jitter or pause)
                        self.current_reel_frames.extend(self.settling_frames)
                        self.settling_frames.clear()
                        self.state = ScrollState.ANALYZING

        # Save frame history
        if gray is not None:
            self.prev_gray = gray.copy()
            self.prev_hash = curr_hash
            if self.reel_anchor_hash is None and curr_hash is not None:
                self.reel_anchor_hash = curr_hash.copy()

        # Buffer frame data depending on state
        frame_dict = {
            "confidence": confidence,
            "label": label,
            "is_deepfake": is_deepfake,
            "fake_type": fake_type,
            "no_face": no_face,
            "is_valid": is_valid,
            "quality_score": quality_score,
            "timestamp": now,
        }
        if self.state == ScrollState.ANALYZING:
            self.current_reel_frames.append(frame_dict)
        elif self.state == ScrollState.SETTLING:
            self.settling_frames.append(frame_dict)

        return is_transition, finalized_data, self.reel_index, len(self.current_reel_frames)

    def _finalize_current_reel(self) -> Optional[FinalizedReelResult]:
        """
        Compute robust video-level consensus using median and trimmed-mean
        statistics over quality-passed frames.
        """
        if not self.current_reel_frames:
            return None

        # Filter for quality-validated face frames
        valid_face_frames = [
            f for f in self.current_reel_frames
            if not f['no_face'] and f.get('is_valid', True)
        ]
        no_face_frames = [f for f in self.current_reel_frames if f['no_face']]
        total_count = len(self.current_reel_frames)
        valid_count = len(valid_face_frames)

        th_high = settings.DETECTION_THRESHOLD       # 0.65
        th_low = settings.DETECTION_THRESHOLD_LOW    # 0.40
        min_req = self.config.min_valid_frames       # 4

        # Case 1: Video had no faces detected throughout
        if valid_count == 0 and len(no_face_frames) >= 2:
            return FinalizedReelResult(
                reel_index=self.reel_index,
                verdict="NO_FACE",
                confidence=0.0,
                fake_frame_ratio=0.0,
                total_frames_collected=total_count,
                valid_frames_analyzed=0,
                notes=f"Reel #{self.reel_index}: No clear human faces detected in video viewport.",
                notification_title=f"Reel #{self.reel_index} Result",
                notification_body="No human faces detected in this reel.",
                notification_level="SILENT",
                haptic_vibration=False,
            )

        # Case 2: Insufficient clear evidence (user scrolled past in <1s or heavy blur)
        if valid_count < min_req:
            avg_c = float(np.mean([f['confidence'] for f in self.current_reel_frames])) if total_count > 0 else 0.0
            return FinalizedReelResult(
                reel_index=self.reel_index,
                verdict="UNCERTAIN",
                confidence=round(avg_c, 4),
                fake_frame_ratio=0.0,
                total_frames_collected=total_count,
                valid_frames_analyzed=valid_count,
                notes=(
                    f"Reel #{self.reel_index} Verdict: UNCERTAIN (Insufficient high-quality frames: "
                    f"{valid_count}/{min_req} required to render reliable verdict)."
                ),
                notification_title=f"Reel #{self.reel_index}: Uncertain",
                notification_body=f"Quick swipe ({valid_count} clean frames). Insufficient evidence to certify.",
                notification_level="SILENT",
                haptic_vibration=False,
            )

        # Case 3: Sufficient quality frames -> Robust consensus
        confs = [f['confidence'] for f in valid_face_frames]
        median_conf = float(np.median(confs))

        # Robust trimmed-mean (10% trim to absorb single-frame outliers)
        if len(confs) >= 6:
            sorted_confs = sorted(confs)
            trim_k = max(1, int(len(sorted_confs) * 0.10))
            trimmed_confs = sorted_confs[trim_k:-trim_k]
            agg_conf = float(np.mean(trimmed_confs))
        else:
            agg_conf = median_conf

        fake_frames = [f for f in valid_face_frames if f['label'] == "DEEPFAKE"]
        fake_ratio = len(fake_frames) / float(valid_count)

        # Which kind of fake dominates the flagged frames (face swap vs whole-video AI generation)?
        ai_n = sum(1 for f in fake_frames if f.get("fake_type") in ("AI_GENERATED", "BOTH"))
        face_n = sum(1 for f in fake_frames if f.get("fake_type") in ("FACE_DEEPFAKE", "BOTH"))
        if ai_n and face_n and min(ai_n, face_n) >= 0.3 * max(ai_n, face_n):
            reel_fake_type = "BOTH"
        elif ai_n > face_n:
            reel_fake_type = "AI_GENERATED"
        else:
            reel_fake_type = "FACE_DEEPFAKE"

        # 3-State Consensus Rule (calibrated to catch partial-angle fakes and eliminate UNCERTAIN traps):
        # A reel is judged by the MAJORITY of its clean frames. The old "any 2 frames >= th_high + 0.04" rule let two noisy
        # frames condemn a real reel (per-frame scores on screen-captured video swing 0.1 <-> 0.99).
        if fake_ratio >= settings.REEL_FAKE_RATIO or (agg_conf >= th_high and fake_ratio >= 0.35):
            verdict = "DEEPFAKE"
            kind_title = {"AI_GENERATED": "AI-generated video", "FACE_DEEPFAKE": "Face deepfake",
                          "BOTH": "Face deepfake + AI-generated"}[reel_fake_type]
            notif_title = f"⚠️ {kind_title}: Reel #{self.reel_index}"
            notif_body = (
                f"Likely {kind_title.lower()} ({round(agg_conf * 100, 1)}% confidence, "
                f"{len(fake_frames)}/{valid_count} frames flagged). Tap for details."
            )
            notif_level = "ALERT"
            haptic = True
        elif fake_ratio <= settings.REEL_REAL_RATIO or agg_conf < th_low:
            verdict = "REAL"
            notif_title = f"✅ Authentic: Reel #{self.reel_index}"
            notif_body = f"Natural human video verified ({round((1.0 - agg_conf) * 100, 1)}% authenticity)."
            notif_level = "INFO"
            haptic = False
        else:
            verdict = "UNCERTAIN"
            notif_title = f"ℹ️ Reel #{self.reel_index}: Uncertain"
            notif_body = f"Borderline confidence ({round(agg_conf * 100, 1)}%). Multi-modal signals inconclusive."
            notif_level = "SILENT"
            haptic = False
        if verdict != "DEEPFAKE":
            reel_fake_type = None

        notes = (
            f"Reel #{self.reel_index} Verdict: {verdict} "
            f"({len(fake_frames)}/{valid_count} clean frames flagged, "
            f"median confidence: {round(median_conf * 100, 1)}%)"
        )

        return FinalizedReelResult(
            reel_index=self.reel_index,
            verdict=verdict,
            confidence=round(agg_conf, 4),
            fake_frame_ratio=round(fake_ratio, 3),
            total_frames_collected=total_count,
            valid_frames_analyzed=valid_count,
            notes=notes,
            notification_title=notif_title,
            notification_body=notif_body,
            notification_level=notif_level,
            haptic_vibration=haptic,
            fake_type=reel_fake_type,
        )
