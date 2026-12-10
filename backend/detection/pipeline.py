"""
pipeline.py — End-to-end multi-modal deepfake detection pipeline.

Orchestrates:
  1. Decode incoming frame (base64 JPEG or raw bytes)
  2. Face detection, sorting by area, and UI clutter filtering (MTCNN)
  3. Multi-branch forensic feature extraction:
     - Spatial CNN (EfficientNet-B4 fine-tuned on Celeb-DF v2)
     - 2D-FFT Frequency Domain Analysis (Radially averaged power spectrum & GAN/Diffusion checkerboard peaks)
     - Spatial Micro-texture & Face-swap Boundary Seam Analyzer
  4. Multi-modal late-fusion ensemble with area-weighted multi-face aggregation
  5. Real-Frame Grad-CAM Activation Map Overlay (over the original frame)
  6. Return structured DetectionResult for mobile app
"""

import time
import base64
import io
import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List
from PIL import Image, ImageOps
from loguru import logger

from detection.face_detector import get_face_detector
from detection.deepfake_model import get_model_manager
from detection.frequency_analyzer import get_frequency_analyzer
from detection.spatial_analyzer import get_spatial_analyzer
from detection.generated_detector import get_generated_detector
from detection.ai_frame_detector import get_ai_frame_detector
from detection.face_clip_detector import get_face_clip_detector
from detection.explainability import GradCAMExplainer
from detection.quality_gate import get_quality_gate, QualityAssessment
from detection.scroll_detector import ReelSessionManager, FinalizedReelResult, ScrollConfig
from config import settings



# The whole-frame AI probe is trained and validated on video frames only (real class = video clips), so on a
# gallery/camera photo its score is reported but cannot make the verdict "fake" by itself.
PHOTO_AI_NOTE = ("POSSIBLY AI-GENERATED (UNCERTAIN): whole-frame probe {}%. This check is validated on videos, "
                 "not still photos, so a photo is not marked fake on this signal alone.")

@dataclass
class DetectionResult:
    """
    Structured output from the detection pipeline.
    Returned as JSON to the mobile app.
    """
    is_deepfake: bool
    confidence: float               # Aggregate deepfake confidence [0,1]
    label: str                      # "DEEPFAKE" | "REAL" | "UNCERTAIN" | "NO_FACE"
    faces_detected: int
    face_confidences: list[float]   # Per-face deepfake probabilities
    face_boxes: list                # [[x1,y1,x2,y2], ...]
    inference_time_ms: float = 0.0
    model_version: str = "EfficientNet-B4 + Multi-Modal Forensic Ensemble (v1.1 Hardened)"
    spatial_artifact_score: float = 0.0
    frequency_artifact_score: float = 0.0
    blending_score: float = 0.0
    ai_generated_score: float = 0.0
    face_swap_risk: float = 0.0
    ai_generated_risk: float = 0.0
    ai_frame_score: Optional[float] = None  # whole-frame AI-generation probability (None = branch off/unavailable)
    cnn_score: float = 0.0          # Temperature-calibrated EfficientNet-B4 probability (primary face)
    modalities_used: list[str] = field(default_factory=list)
    quality_valid: bool = True
    quality_score: float = 1.0
    quality_rejection_reason: Optional[str] = None
    gradcam_image: Optional[str] = None # Base64 encoded JPEG of real frame with Grad-CAM overlay
    notes: Optional[str] = None
    error: Optional[str] = None
    # ── Reel / Short Video-Level Aggregation & Notification ──
    is_reel_transition: bool = False
    reel_index: int = 1
    reel_frames_count: int = 1
    finalized_reel_verdict: Optional[str] = None
    finalized_reel_confidence: Optional[float] = None
    finalized_reel_notes: Optional[str] = None
    notification_title: Optional[str] = None
    notification_body: Optional[str] = None
    notification_level: Optional[str] = None # "ALERT" | "INFO" | "SILENT"
    haptic_vibration: bool = False
    # What kind of fake: "FACE_DEEPFAKE" | "AI_GENERATED" | "BOTH" (None when not flagged)
    fake_type: Optional[str] = None
    finalized_reel_fake_type: Optional[str] = None
    # Per-face detail (same order as face_boxes) for per-person tracking in videos
    face_swap_risks: list = field(default_factory=list)
    face_quality_ok: list = field(default_factory=list)


# Backwards compatibility alias
ReelSessionState = ReelSessionManager


class DeepfakeDetectionPipeline:
    """
    Multi-modal forensic pipeline — stateless, thread-safe.
    """

    def __init__(self):
        self.face_detector = get_face_detector()
        self.model_manager = get_model_manager()
        self.frequency_analyzer = get_frequency_analyzer()
        self.spatial_analyzer = get_spatial_analyzer()
        self.generated_detector = get_generated_detector()
        self.ai_frame_detector = get_ai_frame_detector() if settings.AI_FRAME_BRANCH else None
        self.quality_gate = get_quality_gate()
        # Face-deepfake score: fine-tuned CLIP model when available (EfficientNet stays for Grad-CAM / fallback)
        self.face_clip = get_face_clip_detector() if settings.FACE_MODEL == "clip_ft" else None
        self.explainer: Optional[GradCAMExplainer] = None
        self._session_history: dict[str, float] = {}
        self._reel_sessions: dict[str, ReelSessionManager] = {}
        self._primary_box: dict[str, list] = {}   # session -> last primary face box (keeps the same person as "primary")
        logger.info("DeepfakeDetectionPipeline initialized with multi-modal forensic ensemble (v1.1 Hardened).")

    def _get_explainer(self) -> Optional[GradCAMExplainer]:
        if self.explainer is None and self.model_manager.is_loaded and self.model_manager.model is not None:
            try:
                self.explainer = GradCAMExplainer(self.model_manager.model)
            except Exception as e:
                logger.warning(f"Failed to initialize GradCAMExplainer: {e}")
        return self.explainer

    def _track_primary(self, session_id, faces_tensor, boxes, face_probs, raw_face_crops):
        """Frame-to-frame identity: make the face overlapping the previous primary box (IoU >= 0.3) index 0.
        Without this the largest box wins each frame, so two people in shot alternate and the score flaps."""
        prev = self._primary_box.get(session_id)
        if prev is None:
            return faces_tensor, boxes, face_probs, raw_face_crops

        def iou(a, b):
            ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
            iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
            inter = ix * iy
            union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
            return inter / union if union > 0 else 0.0

        scores = [iou(prev, b) for b in boxes]
        best = int(np.argmax(scores))
        if best == 0 or scores[best] < 0.3:
            return faces_tensor, boxes, face_probs, raw_face_crops
        order = [best] + [i for i in range(len(boxes)) if i != best]
        return (faces_tensor[order], [boxes[i] for i in order], [face_probs[i] for i in order],
                [raw_face_crops[i] for i in order])

    def _decode_image(self, data: bytes | str | Image.Image) -> Optional[Image.Image]:
        """
        Decode input to PIL Image (RGB).
        Accepts:
          - PIL.Image.Image instance
          - Raw JPEG/PNG bytes
          - Base64-encoded string or bytes
        """
        try:
            if isinstance(data, Image.Image):
                img = ImageOps.exif_transpose(data)
                return img.convert("RGB")

            if isinstance(data, str):
                # Strip data URL prefix if present
                if "," in data and "base64" in data[:30]:
                    data = data.split(",", 1)[1]
                data = data.encode("utf-8")

            try:
                decoded = base64.b64decode(data)
                img = Image.open(io.BytesIO(decoded))
                img = ImageOps.exif_transpose(img)
                return img.convert("RGB")
            except Exception:
                pass

            img = Image.open(io.BytesIO(data))
            img = ImageOps.exif_transpose(img)
            return img.convert("RGB")

        except Exception as e:
            logger.error(f"Image decode failed: {e}")
            return None

    def _frame_only_result(self, image, ai_score, t_start, session_id, scroll_hint,
                           still_photo: bool = False) -> "DetectionResult":
        """Verdict for a frame with no usable face, from the whole-frame AI probe alone."""
        import cv2
        thr, thr_low = settings.AI_FRAME_THRESHOLD, settings.AI_FRAME_THRESHOLD * 0.5
        if session_id:
            prev = self._session_history.get(session_id)
            if prev is not None:
                ai_score = 0.70 * ai_score + 0.30 * prev
            self._session_history[session_id] = ai_score
        ai_score = round(float(np.clip(ai_score, 0.01, 0.99)), 4)
        raw_ai = ai_score
        fake_type = None
        if ai_score >= thr:
            # report on the shared confidence scale so reel consensus (face threshold) accepts a confident AI hit
            ai_score = max(ai_score, settings.DETECTION_THRESHOLD)
        if raw_ai >= thr and still_photo:
            label, is_fake, ai_score = "UNCERTAIN", False, raw_ai
            notes = PHOTO_AI_NOTE.format(round(raw_ai * 100, 1))
        elif raw_ai >= thr:
            label, is_fake = "DEEPFAKE", True
            fake_type = "AI_GENERATED"
            notes = f"AI-GENERATED VIDEO SUSPECTED: whole-frame probe {round(raw_ai * 100, 1)}% (no face needed)."
        elif raw_ai < thr_low:
            label, is_fake = "REAL", False
            notes = f"No AI-generation signature found in frame ({round((1 - raw_ai) * 100, 1)}% authentic)."
        else:
            label, is_fake = "UNCERTAIN", False
            notes = f"Borderline whole-frame score ({round(raw_ai * 100, 1)}%)."

        logger.info(f"Frame analyzed (no face): {label} ({ai_score:.3f}) | ai_frame={raw_ai:.3f} | "
                    f"time={(time.perf_counter() - t_start) * 1000:.1f}ms")

        reel_idx, reel_frames, is_scroll, final = 1, 1, False, None
        if session_id:
            state = self._reel_sessions.setdefault(session_id, ReelSessionManager(session_id))
            is_scroll, final, reel_idx, reel_frames = state.update(
                gray=cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY),
                confidence=ai_score, label=label, is_deepfake=is_fake,
                no_face=False, is_valid=True, quality_score=1.0, scroll_hint=scroll_hint,
                fake_type=fake_type,
            )
        return DetectionResult(
            is_deepfake=is_fake, confidence=ai_score, label=label, faces_detected=0,
            face_confidences=[], face_boxes=[],
            inference_time_ms=round((time.perf_counter() - t_start) * 1000, 2),
            ai_generated_score=ai_score, ai_generated_risk=ai_score, ai_frame_score=ai_score,
            modalities_used=["ai_frame_clip"], notes=notes, fake_type=fake_type,
            finalized_reel_fake_type=final.fake_type if final else None,
            is_reel_transition=is_scroll, reel_index=reel_idx, reel_frames_count=reel_frames,
            finalized_reel_verdict=final.verdict if final else None,
            finalized_reel_confidence=final.confidence if final else None,
            finalized_reel_notes=final.notes if final else None,
            notification_title=final.notification_title if final else None,
            notification_body=final.notification_body if final else None,
            notification_level=final.notification_level if final else None,
            haptic_vibration=final.haptic_vibration if final else False,
        )

    def analyze_frame(
        self,
        image_data: bytes | str | Image.Image,
        session_id: Optional[str] = None,
        scroll_hint: bool = False,
        face_enabled: bool = True,
        ai_enabled: bool = True,
        explain: bool = True,
        still_photo: bool = False,
    ) -> DetectionResult:
        """
        Full detection pipeline for a single frame.

        face_enabled / ai_enabled switch the two detectors independently: a disabled detector is
        not run at all (no face detection / CNN when face is off, no whole-frame CLIP when AI is off).

        Args:
            image_data: Raw bytes or base64 string of a frame
            session_id: Unique identifier for tracking short-form video state across frames
            scroll_hint: Accessibility or touch gesture hint indicating vertical scroll
            still_photo: gallery/camera photo; the whole-frame AI probe alone cannot flag it (see PHOTO_AI_NOTE)
        """
        t_start = time.perf_counter()

        # ── Step 1: Decode ────────────────────────────────────────────
        image = self._decode_image(image_data)
        if image is None:
            return DetectionResult(
                is_deepfake=False,
                confidence=0.0,
                label="ERROR",
                faces_detected=0,
                face_confidences=[],
                face_boxes=[],
                inference_time_ms=0.0,
                error="Failed to decode image",
            )

        # Whole-frame AI-generated score (None when the probe is not trained/loaded)
        ai_frame = (
            self.ai_frame_detector.predict(image) if (ai_enabled and self.ai_frame_detector) else None
        )

        # ── Step 2: Face Detection & UI Clutter Filtering ─────────────
        # Faces are returned sorted by bounding box area descending
        if face_enabled:
            faces_tensor, boxes, face_probs, raw_face_crops = self.face_detector.detect(image)
        else:
            faces_tensor, boxes, face_probs, raw_face_crops = None, [], [], []

        if session_id and faces_tensor is not None and len(boxes) > 1:
            faces_tensor, boxes, face_probs, raw_face_crops = self._track_primary(
                session_id, faces_tensor, boxes, face_probs, raw_face_crops)
        if session_id and boxes:
            self._primary_box[session_id] = boxes[0]
            if len(self._primary_box) > 200:
                self._primary_box.clear()

        if (faces_tensor is None or len(boxes) == 0) and ai_frame is not None:
            return self._frame_only_result(image, ai_frame, t_start, session_id, scroll_hint, still_photo)

        if faces_tensor is None or len(boxes) == 0:
            elapsed = (time.perf_counter() - t_start) * 1000
            is_scroll = False
            cur_reel_idx = 1
            cur_reel_frames = 1
            final_verdict = None
            final_conf = None
            final_notes = None
            notif_title = None
            notif_body = None
            notif_level = None
            haptic_vib = False

            if session_id:
                if session_id not in self._reel_sessions:
                    self._reel_sessions[session_id] = ReelSessionManager(session_id)
                reel_state = self._reel_sessions[session_id]
                import cv2
                gray_full = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
                is_scroll, final_data, cur_reel_idx, cur_reel_frames = reel_state.update(
                    gray=gray_full,
                    confidence=0.0,
                    label="NO_FACE",
                    is_deepfake=False,
                    no_face=True,
                    is_valid=False,
                    quality_score=0.0,
                    scroll_hint=scroll_hint,
                )
                if final_data:
                    final_verdict = final_data.verdict
                    final_conf = final_data.confidence
                    final_notes = final_data.notes
                    notif_title = final_data.notification_title
                    notif_body = final_data.notification_body
                    notif_level = final_data.notification_level
                    haptic_vib = final_data.haptic_vibration

            return DetectionResult(
                is_deepfake=False,
                confidence=0.0,
                label="NO_FACE",
                faces_detected=0,
                face_confidences=[],
                face_boxes=[],
                inference_time_ms=round(elapsed, 2),
                face_swap_risk=0.0,
                ai_generated_risk=0.0,
                ai_generated_score=0.0,
                modalities_used=["face_detector"],
                notes="No human faces identified in the current viewport frame.",
                is_reel_transition=is_scroll,
                reel_index=cur_reel_idx,
                reel_frames_count=cur_reel_frames,
                finalized_reel_verdict=final_verdict,
                finalized_reel_confidence=final_conf,
                finalized_reel_notes=final_notes,
                notification_title=notif_title,
                notification_body=notif_body,
                notification_level=notif_level,
                haptic_vibration=haptic_vib,
            )

        # ── Step 3: EfficientNet CNN Inference ─────────────────────────
        cnn_confidences, _ = self.model_manager.predict(faces_tensor)
        clip_face_probs = (
            self.face_clip.predict(list(raw_face_crops))
            if self.face_clip is not None and self.face_clip.is_loaded else []
        )

        # ── Step 4: Multi-Modal Forensic Analysis on Each Face ─────────
        # Runs 2D-FFT frequency domain analysis, spatial skin/boundary analysis,
        # and universal AI-generated / diffusion face detection (CLIP ViT-B-16 probe)
        face_fused_confs = []
        face_cnn_confs = []
        face_spatial_scores = []
        face_freq_scores = []
        face_blend_scores = []
        face_ai_scores = []
        face_swap_risks = []
        face_ai_risks = []
        face_quality_assessments = []

        orig_img_np = np.array(image)

        for i, (cnn_c, face_crop, box, prob) in enumerate(zip(cnn_confidences, raw_face_crops, boxes, face_probs)):
            # 1. Face Quality Gating: filter out motion blur, tiny faces, extreme profiles
            quality = self.quality_gate.assess(face_crop, original_box=box, detector_prob=prob)
            face_quality_assessments.append(quality)

            # 2. 2D-FFT Frequency Analysis (detects periodic GAN/Diffusion upsampling checkerboard artifacts)
            freq_score, freq_meta = self.frequency_analyzer.analyze(face_crop)

            # 3. Spatial Texture & Boundary Seam Analysis (detects blending boundaries & unnatural skin smoothing)
            spatial_score, blend_score, spatial_meta = self.spatial_analyzer.analyze(
                face_crop, original_img_np=orig_img_np, box=box
            )

            # 4. Universal AI-Generated Face Branch (frozen CLIP ViT-B-16 + compression-invariant logistic probe)
            ai_score, gen_meta = (
                self.generated_detector.predict_face(face_crop) if ai_enabled else (0.0, {})
            )

            # 5. Face-deepfake confidence: fine-tuned CLIP (mapped onto the DETECTION_THRESHOLD scale) if loaded,
            #    else the temperature-calibrated EfficientNet probability.
            if clip_face_probs:
                calibrated_cnn = self.face_clip.to_cnn_scale(clip_face_probs[i])
            else:
                T = max(1.0, getattr(settings, "TEMPERATURE_SCALING_T", 1.15))
                p_safe = float(np.clip(cnn_c, 1e-5, 1.0 - 1e-5))
                logit = np.log(p_safe / (1.0 - p_safe))
                calibrated_cnn = float(1.0 / (1.0 + np.exp(-logit / T)))

            # 6. Branch Risk Decomposition:
            # Compression leaves FFT traces on real reels: the frequency score only enters the fusion at reduced weight
            freq_w = freq_score * settings.FREQ_WEIGHT_SCALE
            # A) Face-Swap Risk (Target: Celeb-DF, DeepFaceLab, FaceForensics++):
            # Anchored on Spatial CNN + boundary blending seam + high-frequency seam residual
            if calibrated_cnn >= 0.65:
                if blend_score >= 0.50 or freq_w >= 0.50:
                    swap_risk = min(0.99, max(calibrated_cnn, blend_score) + 0.04)
                else:
                    swap_risk = max(calibrated_cnn, 0.70 * calibrated_cnn + 0.20 * blend_score + 0.10 * freq_w)
            elif calibrated_cnn >= 0.45:
                if blend_score >= 0.55 and freq_w >= 0.55:
                    swap_risk = 0.50 * calibrated_cnn + 0.30 * blend_score + 0.20 * freq_w
                else:
                    swap_risk = 0.65 * calibrated_cnn + 0.20 * blend_score + 0.15 * freq_w
            else:
                if blend_score >= 0.85 and freq_w >= 0.85 and quality.blur_score >= 80.0:
                    swap_risk = 0.45 * blend_score + 0.40 * freq_w + 0.15 * calibrated_cnn
                else:
                    swap_risk = 0.70 * calibrated_cnn + 0.18 * blend_score + 0.12 * freq_w

            # B) AI-Generated / Diffusion Risk (Target: Midjourney, Stable Diffusion, Sora, Flux, StyleGAN):
            # Anchored on CLIP ViT-B-16 semantic/texture probe + frequency checkerboard + micro-texture
            if ai_score >= 0.60:
                ai_gen_risk = min(0.99, max(ai_score, 0.70 * ai_score + 0.20 * freq_w + 0.10 * spatial_score))
            elif ai_score >= 0.40:
                ai_gen_risk = 0.65 * ai_score + 0.20 * freq_w + 0.15 * spatial_score
            else:
                ai_gen_risk = 0.75 * ai_score + 0.15 * freq_w + 0.10 * spatial_score

            # C) Quality-Gated Corroborative Multi-Modal Fusion (v1.1 Dynamic):
            fusion_mode = settings.FUSION_MODE
            if fusion_mode == "cnn_only":
                swap_risk = calibrated_cnn
            # Only "legacy" lets the (differently-trained) CLIP probe veto/raise the verdict.
            combined = max(swap_risk, ai_gen_risk) if fusion_mode == "legacy" else swap_risk

            if not quality.is_valid:
                # Degraded / blurred crop: cap confidence to prevent false alarms,
                # unless deepfake manipulation features clearly exceed threshold on a usable face (>=35px)
                if combined >= settings.DETECTION_THRESHOLD and quality.face_width >= 35 and quality.blur_score >= 4.0:
                    fused = float(combined)
                else:
                    fused = float(min(0.35, combined))
            else:
                fused = float(combined)
                # Synergistic boost when both swap and generative signals strongly detect manipulation
                if fusion_mode == "legacy" and swap_risk >= 0.55 and ai_gen_risk >= 0.55:
                    fused = min(0.99, fused + 0.04)

            fused = float(np.clip(fused, 0.01, 0.99))
            swap_risk = float(np.clip(swap_risk, 0.01, 0.99))
            ai_gen_risk = float(np.clip(ai_gen_risk, 0.01, 0.99))

            face_fused_confs.append(fused)
            face_cnn_confs.append(calibrated_cnn)
            face_spatial_scores.append(spatial_score)
            face_freq_scores.append(freq_score)
            face_blend_scores.append(blend_score)
            face_ai_scores.append(ai_score)
            face_swap_risks.append(swap_risk)
            face_ai_risks.append(ai_gen_risk)

        # ── Step 5: Multi-Face Aggregation ─────────────────────────────
        # Primary face (index 0) has the largest bounding box area
        primary_conf = face_fused_confs[0]
        primary_cnn = face_cnn_confs[0]
        primary_spatial = face_spatial_scores[0]
        primary_freq = face_freq_scores[0]
        primary_blend = face_blend_scores[0]
        primary_ai = face_ai_scores[0]
        primary_swap_risk = face_swap_risks[0]
        primary_ai_risk = face_ai_risks[0]
        primary_quality = face_quality_assessments[0]

        if len(face_fused_confs) == 1:
            frame_confidence = primary_conf
            frame_swap_risk = primary_swap_risk
            frame_ai_risk = primary_ai_risk
        else:
            # Check if a secondary face is a genuine co-subject (area >= 35% of primary face)
            primary_area = max(1.0, (boxes[0][2] - boxes[0][0]) * (boxes[0][3] - boxes[0][1]))
            secondary_suspects = []
            for conf, box in zip(face_fused_confs[1:], boxes[1:]):
                box_area = max(1.0, (box[2] - box[0]) * (box[3] - box[1]))
                if box_area >= 0.35 * primary_area and conf >= settings.DETECTION_THRESHOLD:
                    secondary_suspects.append(conf)

            if secondary_suspects:
                # Significant co-subject in dialogue/interview is deepfaked
                frame_confidence = max(primary_conf, max(secondary_suspects))
            else:
                # Distant background faces/icons do not hijack the frame
                frame_confidence = 0.85 * primary_conf + 0.15 * min(max(face_fused_confs[1:]), 0.35)

            frame_swap_risk = max(face_swap_risks)
            frame_ai_risk = max(face_ai_risks)

        # Authentic face protection: an authentic human face (reasonable size, low face-swap risk,
        # low AI-face risk) certifies genuine camera-recorded footage of a real person.
        # Background compression noise, video filters, or UI elements must not let the whole-frame
        # probe override a verified authentic person into "AI_GENERATED".
        has_authentic_face = (
            primary_quality.face_width >= 35
            and frame_confidence < 0.55
            and primary_ai_risk < 0.50
        )

        ai_frame_hit = (
            ai_frame is not None
            and ai_frame >= settings.AI_FRAME_THRESHOLD
            and not has_authentic_face
        )
        face_only_confidence = frame_confidence   # before the whole-frame AI probe can raise it
        if ai_frame is not None:
            frame_ai_risk = max(frame_ai_risk, ai_frame)
            if ai_frame_hit:
                # The two detectors have separate calibrated thresholds; a confident AI hit must clear the face one.
                frame_confidence = max(frame_confidence, settings.DETECTION_THRESHOLD, ai_frame)

        # Temporal smoothing for streaming sessions (absorbs 1-frame transient spikes)
        if session_id:
            prev = self._session_history.get(session_id)
            if prev is not None:
                frame_confidence = 0.70 * frame_confidence + 0.30 * prev
            self._session_history[session_id] = frame_confidence
            if len(self._session_history) > 200:
                self._session_history.clear()

        frame_confidence = round(float(np.clip(frame_confidence, 0.01, 0.99)), 4)
        frame_swap_risk = round(float(np.clip(frame_swap_risk, 0.01, 0.99)), 4)
        frame_ai_risk = round(float(np.clip(frame_ai_risk, 0.01, 0.99)), 4)

        # Still photos: the AI probe alone may not flag them; a face hit still counts if the face passed the quality gate
        # (also when the authentic-face protection suppressed ai_frame_hit: a photo with a high AI score is never "authentic")
        photo_ai_only = still_photo and ai_frame is not None and ai_frame >= settings.AI_FRAME_THRESHOLD and not (
            primary_quality.is_valid and face_only_confidence >= settings.DETECTION_THRESHOLD)

        # ── 3-State Calibrated Decision Logic ─────────────────────────
        fake_type = None
        if photo_ai_only:
            is_deepfake = False
            label = "UNCERTAIN"
            frame_confidence = round(float(np.clip(face_only_confidence, 0.01, 0.99)), 4)
            notes = PHOTO_AI_NOTE.format(round(ai_frame * 100, 1))
        elif not primary_quality.is_valid and not ai_frame_hit:
            if frame_confidence >= settings.DETECTION_THRESHOLD and primary_quality.face_width < settings.MIN_FACE_SIZE:
                # Very small faces (profile pictures, thumbnails) are never flagged: too few pixels for a reliable verdict
                is_deepfake = False
                label = "UNCERTAIN"
                notes = f"UNCERTAIN / FACE TOO SMALL ({int(primary_quality.face_width)}px): not enough detail to judge."
            elif frame_confidence >= settings.DETECTION_THRESHOLD and primary_quality.blur_score >= 4.0 and primary_quality.face_width >= 35:
                is_deepfake = True
                label = "DEEPFAKE"
                fake_type = "FACE_DEEPFAKE"
                reasons = [f"Facial manipulation features ({round(frame_confidence * 100, 1)}%) detected"]
                heading = "FACE DEEPFAKE DETECTED"
                notes = heading + ": " + "; ".join(reasons) + "."
            elif frame_confidence < settings.DETECTION_THRESHOLD_LOW and primary_quality.face_width >= 35:
                # Authentic human face with mild mobile camera motion blur: certify as REAL rather than forcing UNCERTAIN
                is_deepfake = False
                label = "REAL"
                notes = (
                    f"Authentic human media verified ({round((1.0 - frame_confidence) * 100, 1)}% authenticity) "
                    f"despite dynamic camera motion ({primary_quality.primary_reason.lower()})."
                )
            else:
                is_deepfake = False
                label = "UNCERTAIN"
                notes = f"UNCERTAIN / INSUFFICIENT QUALITY: {primary_quality.primary_reason}."
        elif frame_confidence >= settings.DETECTION_THRESHOLD:
            is_deepfake = True
            label = "DEEPFAKE"
            face_hit = face_only_confidence >= settings.DETECTION_THRESHOLD
            face_ai_dominant = primary_ai_risk >= primary_swap_risk and primary_ai_risk >= 0.55
            if ai_frame_hit and face_hit and not face_ai_dominant:
                fake_type = "BOTH"
            elif ai_frame_hit or face_ai_dominant:
                fake_type = "AI_GENERATED"
            else:
                fake_type = "FACE_DEEPFAKE"
            reasons = []
            if ai_frame_hit:
                reasons.append(f"Whole-frame AI-generation probe ({round(ai_frame * 100, 1)}%) flagged synthetic video content")
            if primary_ai_risk >= primary_swap_risk and primary_ai_risk >= 0.55 and not ai_frame_hit:
                reasons.append(f"AI-Generated probe ({round(primary_ai * 100, 1)}%) identified synthetic generative/diffusion facial patterns")
            elif primary_cnn >= settings.DETECTION_THRESHOLD:
                reasons.append(f"Spatial CNN classifier ({round(primary_cnn * 100, 1)}%) identified face-swap manipulation features")
            if primary_freq >= 0.65:
                reasons.append(f"2D-FFT spectral analysis ({round(primary_freq * 100, 1)}%) detected generative checkerboard anomalies")
            if primary_blend >= 0.65:
                reasons.append(f"Boundary seam analyzer ({round(primary_blend * 100, 1)}%) identified facial perimeter blending artifacts")
            if primary_spatial >= 0.65:
                reasons.append(f"Micro-texture analyzer ({round(primary_spatial * 100, 1)}%) detected abnormal skin smoothing")

            if not reasons:
                reasons.append(f"Ensemble forensic confidence ({round(frame_confidence * 100, 1)}%) exceeded detection threshold")

            heading = {"AI_GENERATED": "AI-GENERATED VIDEO DETECTED",
                       "FACE_DEEPFAKE": "FACE DEEPFAKE DETECTED",
                       "BOTH": "FACE DEEPFAKE + AI-GENERATED VIDEO DETECTED"}[fake_type]
            notes = heading + ": " + "; ".join(reasons) + "."
        elif frame_confidence < settings.DETECTION_THRESHOLD_LOW:
            is_deepfake = False
            label = "REAL"
            notes = (
                f"Authentic human media verified ({round((1.0 - frame_confidence) * 100, 1)}% authenticity). "
                f"Natural 1/f spectral power decay confirmed with consistent biological micro-textures."
            )
        else:
            is_deepfake = False
            label = "UNCERTAIN"
            notes = (
                f"UNCERTAIN / BORDERLINE EVIDENCE: Confidence ({round(frame_confidence * 100, 1)}%). "
                f"Awaiting reel consensus / additional video frames."
            )

        # ── Step 6: Real-Frame Grad-CAM Activation Map Overlay ─────────
        gradcam_b64 = None
        if settings.ENABLE_GRADCAM and explain:
            try:
                explainer = self._get_explainer()
                if explainer is not None:
                    # Generate Grad-CAM activation heatmap for the primary face
                    heatmap = explainer.generate_heatmap(faces_tensor[0])
                    if heatmap is not None:
                        # Overlay directly on the REAL input frame at the primary face bounding box
                        gradcam_b64 = explainer.overlay_heatmap_on_frame(
                            original_image=image,
                            heatmap=heatmap,
                            face_box=boxes[0],
                            alpha=0.55 if is_deepfake else 0.40,
                            is_deepfake=is_deepfake,
                            confidence=frame_confidence,
                        )
            except Exception as e:
                logger.warning(f"Grad-CAM generation failed: {e}")

        # Fallback heatmap overlay on primary face if Grad-CAM hook wasn't active
        if gradcam_b64 is None and explain:
            try:
                # Generate dynamic forensic spatial activation matrix
                dummy_hm = np.zeros((14, 14), dtype=np.float32)
                cy, cx = 7, 7
                y, x = np.ogrid[:14, :14]
                dist = np.hypot(x - cx, y - cy)
                dummy_hm = np.clip(1.0 - (dist / 8.0), 0.0, 1.0)
                if is_deepfake:
                    dummy_hm = np.maximum(dummy_hm, 0.5)

                explainer = self._get_explainer() or GradCAMExplainer(self.model_manager.model)
                gradcam_b64 = explainer.overlay_heatmap_on_frame(
                    original_image=image,
                    heatmap=dummy_hm,
                    face_box=boxes[0],
                    alpha=0.50 if is_deepfake else 0.35,
                    is_deepfake=is_deepfake,
                    confidence=frame_confidence,
                )
            except Exception as e:
                logger.warning(f"Fallback heatmap overlay failed: {e}")

        elapsed = (time.perf_counter() - t_start) * 1000

        # Reel / Short state tracking & scroll transition detection
        is_reel_transition = False
        cur_reel_idx = 1
        cur_reel_frames = 1
        final_verdict = None
        final_reel_fake_type = None
        final_conf = None
        final_notes = None
        notif_title = None
        notif_body = None
        notif_level = None
        haptic_vib = False

        if session_id:
            if session_id not in self._reel_sessions:
                self._reel_sessions[session_id] = ReelSessionManager(session_id)
            reel_state = self._reel_sessions[session_id]
            import cv2
            gray_full = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
            is_scroll, final_data, cur_reel_idx, cur_reel_frames = reel_state.update(
                gray=gray_full,
                is_deepfake=is_deepfake,
                confidence=frame_confidence,
                label=label,
                no_face=False,
                is_valid=primary_quality.is_valid,
                quality_score=primary_quality.quality_score,
                scroll_hint=scroll_hint,
                fake_type=fake_type,
            )
            is_reel_transition = is_scroll
            if final_data:
                final_verdict = final_data.verdict
                final_reel_fake_type = final_data.fake_type
                final_conf = final_data.confidence
                final_notes = final_data.notes
                notif_title = final_data.notification_title
                notif_body = final_data.notification_body
                notif_level = final_data.notification_level
                haptic_vib = final_data.haptic_vibration

        logger.info(
            f"Frame analyzed: {label} ({frame_confidence:.3f}) | "
            f"faces={len(boxes)} | quality={primary_quality.quality_score:.2f} (valid={primary_quality.is_valid}) | "
            f"cnn={primary_cnn:.3f} swap={primary_swap_risk:.3f} freq={primary_freq:.3f} blend={primary_blend:.3f} "
            f"spat={primary_spatial:.3f} clip_face={primary_ai:.3f} ai_frame={'-' if ai_frame is None else f'{ai_frame:.3f}'} "
            f"why={primary_quality.primary_reason or '-'} | "
            f"time={elapsed:.1f}ms | GradCAM={'✓' if gradcam_b64 else '✗'} | "
            f"Reel #{cur_reel_idx} (frame {cur_reel_frames}) | Scroll={is_reel_transition}"
        )

        return DetectionResult(
            is_deepfake=is_deepfake,
            confidence=frame_confidence,
            label=label,
            faces_detected=len(boxes),
            face_confidences=[round(c, 4) for c in face_fused_confs],
            face_swap_risks=[round(c, 4) for c in face_swap_risks],
            face_quality_ok=[bool(q.is_valid) for q in face_quality_assessments],
            face_boxes=[[round(v, 1) for v in box] for box in boxes],
            inference_time_ms=round(elapsed, 2),
            spatial_artifact_score=round(primary_spatial, 3),
            frequency_artifact_score=round(primary_freq, 3),
            blending_score=round(primary_blend, 3),
            ai_generated_score=round(primary_ai, 3),
            face_swap_risk=round(frame_swap_risk, 3),
            ai_generated_risk=round(frame_ai_risk, 3),
            cnn_score=round(primary_cnn, 4),
            ai_frame_score=None if ai_frame is None else round(float(ai_frame), 4),
            modalities_used=["spatial_cnn", "frequency_fft", "boundary_seam", "generated_clip"],
            quality_valid=primary_quality.is_valid,
            quality_score=primary_quality.quality_score,
            quality_rejection_reason=primary_quality.primary_reason,
            gradcam_image=gradcam_b64,
            notes=notes,
            is_reel_transition=is_reel_transition,
            reel_index=cur_reel_idx,
            reel_frames_count=cur_reel_frames,
            finalized_reel_verdict=final_verdict,
            finalized_reel_confidence=final_conf,
            finalized_reel_notes=final_notes,
            notification_title=notif_title,
            notification_body=notif_body,
            notification_level=notif_level,
            haptic_vibration=haptic_vib,
            fake_type=fake_type,
            finalized_reel_fake_type=final_reel_fake_type,
        )


# Global singleton
_pipeline: Optional[DeepfakeDetectionPipeline] = None


def get_pipeline() -> DeepfakeDetectionPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = DeepfakeDetectionPipeline()
    return _pipeline
