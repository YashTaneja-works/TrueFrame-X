"""
test_scroll_detector.py — Verification test suite for multi-signal scroll detection
and reel-level consensus aggregation (Deployment-Hardening Layer v1.1).

Tests:
1. VisionScrollDetector:
   - Stillness / minimal motion produces small shift_fraction (< 0.05)
   - Vertical phase correlation shift detection (shift_fraction >= 0.12)
   - Perceptual dHash Hamming distance calculation
   - UI anchor edge stability calculation
2. ReelSessionManager:
   - State machine lifecycle (IDLE -> ANALYZING -> SWIPING -> SETTLING -> DONE)
   - Transient single-frame anomaly rejection via median consensus
   - 3-state verdict generation (REAL, DEEPFAKE, UNCERTAIN)
   - Mobile notification generation (title, body, level, haptic vibration)
3. Quality gating filtering in aggregation:
   - Low-quality frames (blurred/occluded) excluded from consensus
"""

import os
import sys
import time
import numpy as np
import pytest

# Ensure backend root in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Ensure utf-8 stdout
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from detection.scroll_detector import (
    VisionScrollDetector,
    ReelSessionManager,
    ScrollConfig,
    ScrollState,
    FinalizedReelResult,
)


def create_synthetic_frame(h: int = 320, w: int = 180, pattern_id: int = 0, shift_y: int = 0) -> np.ndarray:
    """
    Create a synthetic frame with realistic video-like structure:
    - distinct pattern_id produces different central dHash
    - shift_y translates the internal content vertically
    - includes stationary UI regions at top and bottom right
    """
    img = np.zeros((h, w), dtype=np.uint8)

    # Base background gradient based on pattern_id
    if pattern_id == 0:
        for y in range(h):
            img[y, :] = ((y + shift_y) * 2) % 256
        for y in range(60, h - 60, 40):
            actual_y = (y + shift_y) % h
            img[max(0, actual_y - 8):min(h, actual_y + 8), 20:w - 20] = 230
    else:
        # Pattern 1 has vertical bars and different intensity to ensure high dHash distance
        for x in range(w):
            img[:, x] = (x * 3) % 256
        for y in range(40, h - 40, 30):
            actual_y = (y + shift_y) % h
            img[max(0, actual_y - 4):min(h, actual_y + 4), 10:w - 10] = 50

    # Stationary UI Top Bar (header icon)
    img[0:30, :] = 20
    img[8:22, 10:30] = 255

    # Stationary UI Right Action Column (like/share icons)
    for icon_y in [160, 200, 240]:
        img[icon_y:icon_y + 16, w - 25:w - 10] = 255

    # Stationary UI Bottom Bar (caption area)
    img[h - 35:h, :] = 20
    img[h - 25:h - 15, 10:80] = 200

    return img


class TestVisionScrollDetector:
    def test_still_frames_vertical_shift(self):
        detector = VisionScrollDetector(ScrollConfig())
        frame1 = create_synthetic_frame(shift_y=0)
        frame2 = create_synthetic_frame(shift_y=1)  # 1px jitter

        shift_frac, conf = detector.estimate_vertical_shift(frame1, frame2)
        assert shift_frac < 0.05
        assert conf > 0.0

    def test_vertical_swipe_shift(self):
        detector = VisionScrollDetector(ScrollConfig())
        frame1 = create_synthetic_frame(h=320, w=180, shift_y=0)
        frame2 = create_synthetic_frame(h=320, w=180, shift_y=60)  # 60/320 = 18.75% shift

        shift_frac, conf = detector.estimate_vertical_shift(frame1, frame2)
        assert shift_frac >= 0.12
        assert conf > 0.05

    def test_dhash_different_content(self):
        detector = VisionScrollDetector(ScrollConfig())
        f1 = create_synthetic_frame(pattern_id=0)
        f2 = create_synthetic_frame(pattern_id=1)

        h1 = detector.compute_dhash(f1)
        h2 = detector.compute_dhash(f2)
        dist = detector.compute_hash_distance(h1, h2)

        # Different patterns should have significant Hamming distance (>= 16)
        assert dist >= 16

    def test_ui_anchor_stability(self):
        detector = VisionScrollDetector(ScrollConfig())
        f1 = create_synthetic_frame(pattern_id=0, shift_y=0)
        f2 = create_synthetic_frame(pattern_id=0, shift_y=2)

        stability = detector.compute_ui_anchor_stability(f1, f2)
        assert stability > 0.35


class TestReelSessionManager:
    def test_single_frame_anomaly_rejection(self):
        """
        Critical test: If 4 frames are authentic (conf=0.15) and 1 frame has a transient artifact
        (conf=0.88), the reel-level consensus MUST filter the anomaly and declare REAL.
        """
        config = ScrollConfig(settle_time_ms=300.0)
        mgr = ReelSessionManager(session_id="test_session_anomaly", config=config)
        reel1_frame = create_synthetic_frame(pattern_id=0, shift_y=0)

        # 4 genuine frames
        for i in range(4):
            mgr.update(
                gray=reel1_frame,
                confidence=0.15,
                label="REAL",
                is_deepfake=False,
                no_face=False,
                is_valid=True,
                quality_score=0.90,
                now=10.0 + i * 0.1,
            )

        # 1 transient false positive frame (glitch / lighting change)
        mgr.update(
            gray=reel1_frame,
            confidence=0.88,
            label="DEEPFAKE",
            is_deepfake=True,
            no_face=False,
            is_valid=True,
            quality_score=0.92,
            now=10.4,
        )

        # User scrolls to next reel: swipe frame (vertical shift + scroll_hint)
        swipe_frame = create_synthetic_frame(pattern_id=0, shift_y=70)
        mgr.update(
            gray=swipe_frame,
            confidence=0.20,
            label="REAL",
            is_deepfake=False,
            no_face=False,
            is_valid=True,
            quality_score=0.85,
            scroll_hint=True,
            now=10.5,
        )

        # Settle on new reel (different pattern, stillness > 350ms)
        settled_frame = create_synthetic_frame(pattern_id=1, shift_y=0)
        # First frame of new reel (transition between swipe and new reel)
        mgr.update(
            gray=settled_frame,
            confidence=0.10,
            label="REAL",
            is_deepfake=False,
            no_face=False,
            is_valid=True,
            quality_score=0.90,
            now=10.6,
        )
        # Second frame of new reel (stillness detected -> starts settle timer)
        mgr.update(
            gray=settled_frame,
            confidence=0.10,
            label="REAL",
            is_deepfake=False,
            no_face=False,
            is_valid=True,
            quality_score=0.90,
            now=10.7,
        )

        # Third frame of new reel (elapsed stillness 400ms >= 300ms settle time)
        is_scroll, final_data, reel_idx, frame_cnt = mgr.update(
            gray=settled_frame,
            confidence=0.10,
            label="REAL",
            is_deepfake=False,
            no_face=False,
            is_valid=True,
            quality_score=0.90,
            now=11.1,
        )

        assert is_scroll is True
        assert final_data is not None
        assert isinstance(final_data, FinalizedReelResult)
        # Consensus verdict MUST be REAL, successfully suppressing the single-frame false alarm!
        assert final_data.verdict == "REAL"
        assert final_data.confidence < 0.40
        assert final_data.haptic_vibration is False
        assert final_data.notification_level == "INFO"
        print(f"Verified anomaly rejection: verdict={final_data.verdict}, conf={final_data.confidence:.3f}")

    def test_deepfake_consensus_triggers_alert_and_haptic(self):
        """
        Deepfake video with consistent high-confidence manipulation frames
        MUST trigger ALERT notification and haptic vibration on scroll.
        """
        config = ScrollConfig(settle_time_ms=300.0)
        mgr = ReelSessionManager(session_id="test_session_df", config=config)
        reel1_frame = create_synthetic_frame(pattern_id=0, shift_y=0)

        # 5 deepfake frames
        for i in range(5):
            mgr.update(
                gray=reel1_frame,
                confidence=0.91,
                label="DEEPFAKE",
                is_deepfake=True,
                no_face=False,
                is_valid=True,
                quality_score=0.95,
                now=20.0 + i * 0.1,
            )

        # Swipe
        swipe = create_synthetic_frame(pattern_id=0, shift_y=80)
        mgr.update(
            gray=swipe,
            confidence=0.85,
            label="DEEPFAKE",
            is_deepfake=True,
            no_face=False,
            is_valid=True,
            quality_score=0.90,
            scroll_hint=True,
            now=20.5,
        )

        # Settled frame after stillness
        settled = create_synthetic_frame(pattern_id=1, shift_y=0)
        mgr.update(gray=settled, confidence=0.80, label="DEEPFAKE", is_deepfake=True, no_face=False, is_valid=True, quality_score=0.90, now=20.6)
        mgr.update(gray=settled, confidence=0.80, label="DEEPFAKE", is_deepfake=True, no_face=False, is_valid=True, quality_score=0.90, now=20.7)
        is_scroll, final_data, _, _ = mgr.update(
            gray=settled,
            confidence=0.80,
            label="DEEPFAKE",
            is_deepfake=True,
            no_face=False,
            is_valid=True,
            quality_score=0.90,
            now=21.1,
        )

        assert is_scroll is True
        assert final_data is not None
        assert final_data.verdict == "DEEPFAKE"
        assert final_data.confidence >= 0.65
        assert final_data.haptic_vibration is True
        assert final_data.notification_level == "ALERT"
        assert "Face deepfake" in final_data.notification_title
        assert final_data.fake_type == "FACE_DEEPFAKE"
        print(f"Verified deepfake alert: title='{final_data.notification_title}', haptic={final_data.haptic_vibration}")

    @staticmethod
    def _reel_verdict(fake_types):
        """Feed one reel of flagged frames with the given per-frame fake types, then scroll away."""
        mgr = ReelSessionManager(session_id="test_fake_type", config=ScrollConfig(settle_time_ms=300.0))
        reel1 = create_synthetic_frame(pattern_id=0, shift_y=0)
        for i, ft in enumerate(fake_types):
            mgr.update(gray=reel1, confidence=0.91, label="DEEPFAKE", is_deepfake=True, no_face=False,
                       is_valid=True, quality_score=0.95, now=20.0 + i * 0.1, fake_type=ft)
        mgr.update(gray=create_synthetic_frame(pattern_id=0, shift_y=80), confidence=0.85, label="DEEPFAKE",
                   is_deepfake=True, no_face=False, is_valid=True, quality_score=0.90, scroll_hint=True, now=20.5)
        settled = create_synthetic_frame(pattern_id=1, shift_y=0)
        mgr.update(gray=settled, confidence=0.8, label="DEEPFAKE", is_deepfake=True, no_face=False,
                   is_valid=True, quality_score=0.9, now=20.6)
        mgr.update(gray=settled, confidence=0.8, label="DEEPFAKE", is_deepfake=True, no_face=False,
                   is_valid=True, quality_score=0.9, now=20.7)
        _, final, _, _ = mgr.update(gray=settled, confidence=0.8, label="DEEPFAKE", is_deepfake=True,
                                    no_face=False, is_valid=True, quality_score=0.9, now=21.1)
        return final

    def test_reel_verdict_distinguishes_ai_generated_from_face_deepfake(self):
        ai = self._reel_verdict(["AI_GENERATED"] * 5)
        assert ai.verdict == "DEEPFAKE" and ai.fake_type == "AI_GENERATED"
        assert "AI-generated video" in ai.notification_title

        face = self._reel_verdict(["FACE_DEEPFAKE"] * 5)
        assert face.fake_type == "FACE_DEEPFAKE"

        both = self._reel_verdict(["AI_GENERATED"] * 3 + ["FACE_DEEPFAKE"] * 2)
        assert both.fake_type == "BOTH"

    def test_invalid_quality_frames_filtered(self):
        """
        Low-quality frames rejected by FaceQualityGate should NOT bias consensus aggregation.
        """
        config = ScrollConfig(settle_time_ms=300.0)
        mgr = ReelSessionManager(session_id="test_session_quality", config=config)
        reel1_frame = create_synthetic_frame(pattern_id=0, shift_y=0)

        # 4 high quality real frames
        for i in range(4):
            mgr.update(
                gray=reel1_frame,
                confidence=0.12,
                label="REAL",
                is_deepfake=False,
                no_face=False,
                is_valid=True,
                quality_score=0.92,
                now=30.0 + i * 0.1,
            )

        # 3 blurred/occluded invalid frames with high fake score
        for i in range(3):
            mgr.update(
                gray=reel1_frame,
                confidence=0.95,
                label="DEEPFAKE",
                is_deepfake=True,
                no_face=False,
                is_valid=False,  # REJECTED BY QUALITY GATE
                quality_score=0.20,
                now=30.4 + i * 0.1,
            )

        # Swipe & Settle
        swipe = create_synthetic_frame(pattern_id=0, shift_y=90)
        mgr.update(gray=swipe, confidence=0.15, label="REAL", is_deepfake=False, no_face=False, is_valid=True, quality_score=0.85, scroll_hint=True, now=30.7)
        settled = create_synthetic_frame(pattern_id=1, shift_y=0)
        mgr.update(gray=settled, confidence=0.15, label="REAL", is_deepfake=False, no_face=False, is_valid=True, quality_score=0.85, now=30.8)
        mgr.update(gray=settled, confidence=0.15, label="REAL", is_deepfake=False, no_face=False, is_valid=True, quality_score=0.85, now=30.9)
        is_scroll, final_data, _, _ = mgr.update(
            gray=settled,
            confidence=0.15,
            label="REAL",
            is_deepfake=False,
            no_face=False,
            is_valid=True,
            quality_score=0.85,
            now=31.3,
        )

        assert is_scroll is True
        assert final_data is not None
        # Quality-filtered frames must have been ignored from valid count
        assert final_data.valid_frames_analyzed == 4
        assert final_data.verdict == "REAL"
        assert final_data.confidence < 0.20
        print(f"Verified quality filtering: valid_frames={final_data.valid_frames_analyzed}, verdict={final_data.verdict}")


class TestPipelineScrollIntegration:
    def test_pipeline_no_face_session_scroll(self):
        """Verify that DeepfakeDetectionPipeline tracks sessions and emits finalized reel results on scroll."""
        import io
        from PIL import Image
        from detection.pipeline import DeepfakeDetectionPipeline

        pipeline = DeepfakeDetectionPipeline()
        pipeline.ai_frame_detector = None   # this test is about face-less scroll sessions, not the whole-frame AI probe
        sid = "integration_test_session_1"

        f1 = create_synthetic_frame(pattern_id=0)
        f2 = create_synthetic_frame(pattern_id=1)
        img1 = Image.fromarray(f1).convert("RGB")
        img2 = Image.fromarray(f2).convert("RGB")

        buf1 = io.BytesIO()
        img1.save(buf1, format="JPEG")
        b1 = buf1.getvalue()

        buf2 = io.BytesIO()
        img2.save(buf2, format="JPEG")
        b2 = buf2.getvalue()

        # Frame 1: Watching reel 1
        r1 = pipeline.analyze_frame(b1, session_id=sid)
        assert r1.label == "NO_FACE"
        assert r1.is_reel_transition is False
        assert r1.reel_index == 1

        # Frame 2: Watching reel 1
        r2 = pipeline.analyze_frame(b1, session_id=sid)
        assert r2.is_reel_transition is False

        # Frame 3: Swipe event to next reel
        r3 = pipeline.analyze_frame(b2, session_id=sid, scroll_hint=True)
        assert r3.is_reel_transition is False

        # Frame 4: Reel 2 still frame
        r4 = pipeline.analyze_frame(b2, session_id=sid)

        # Wait for settling duration (350ms)
        time.sleep(0.40)

        # Frame 5: Reel 2 settled frame -> should emit is_reel_transition=True for reel 1!
        r5 = pipeline.analyze_frame(b2, session_id=sid)
        assert r5.is_reel_transition is True
        assert r5.finalized_reel_verdict == "NO_FACE"
        assert r5.notification_level == "SILENT"
        assert r5.reel_index == 2
        print(f"Pipeline scroll integration verified: verdict={r5.finalized_reel_verdict}, reel_idx={r5.reel_index}")


if __name__ == "__main__":
    pytest.main(["-v", __file__])

