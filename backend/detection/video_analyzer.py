"""
video_analyzer.py — Clip-level analysis with independent Face-Deepfake and AI-Generated detectors.

Implements the decision logic of the project plan (sections 11, 17-20, 22):
    sample frames -> per-frame scores -> temporal aggregation -> per-detector evidence -> one of
    AUTHENTIC | FACE_DEEPFAKE | AI_GENERATED | INSUFFICIENT

Either detector can be switched off; a disabled detector is not executed at all. A detector that is
enabled but unavailable (AI probe not trained yet) is reported as such and can never vote "authentic".
"""

import time
from dataclasses import dataclass, field, asdict
from typing import List, Optional

import cv2
import numpy as np
from PIL import Image
from loguru import logger

from config import settings
from detection.aggregate import aggregate, MODES as AGG_MODES
from detection.face_tracks import build_tracks

# frames sampled per analysis mode: (target valid frames, max frames read)
MODES = {"fast": (8, 16), "balanced": (24, 40), "accurate": (40, 64)}
# sensitivity shifts both thresholds (lower threshold = flags more)
SENSITIVITY = {"low": +0.10, "medium": 0.0, "high": -0.10}


@dataclass
class DetectorEvidence:
    enabled: bool
    available: bool = True
    valid_frames: int = 0
    score: Optional[float] = None          # median over valid frames
    flagged_fraction: Optional[float] = None
    threshold: Optional[float] = None
    flagged: bool = False
    note: str = ""


@dataclass
class VideoVerdict:
    state: str                              # AUTHENTIC | FACE_DEEPFAKE | AI_GENERATED | INSUFFICIENT
    headline: str
    confidence: Optional[float]
    face: DetectorEvidence
    ai: DetectorEvidence
    frames_read: int
    mode: str
    sensitivity: str
    latency_s: float
    series: List[dict] = field(default_factory=list)   # per-frame scores for plotting/debugging

    def to_dict(self):
        return asdict(self)


def sample_frames(path: str, max_frames: int):
    cap = cv2.VideoCapture(path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total <= 0:
        cap.release()
        return
    for i in np.linspace(0, total - 1, min(max_frames, total), dtype=int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, bgr = cap.read()
        if ok:
            yield int(i), Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    cap.release()


def _evidence(scores: List[float], thr: float, enabled: bool, available: bool = True, note: str = "", agg: str = "median"):
    ev = DetectorEvidence(enabled=enabled, available=available, threshold=round(thr, 3), note=note)
    ev.valid_frames = len(scores)
    if scores:
        ev.score = round(aggregate(scores, agg if agg in AGG_MODES else "median"), 4)
        ev.flagged_fraction = round(float(np.mean([s >= thr for s in scores])), 3)
        ev.flagged = ev.score >= thr and ev.flagged_fraction >= settings.MIN_FLAGGED_FRAME_FRACTION
    return ev


def track_evidence(face_frames, thr: float, agg: str = "median"):
    """Judge each person's track on its own; report the most suspicious track that has enough quality-valid frames.
    None when no track is long enough (the caller keeps the frame-level evidence)."""
    tracks = [t for t in build_tracks(face_frames) if len(t.scores) >= settings.MIN_VALID_FRAMES]
    if not tracks:
        return None
    evs = [_evidence(t.scores, thr, True, agg=agg) for t in tracks]
    best = max(evs, key=lambda e: (e.flagged, e.score))
    best.note = f"{len(tracks)} face track(s)"
    return best


def analyze_video(
    path: str,
    pipeline,
    face_enabled: bool = True,
    ai_enabled: bool = True,
    mode: str = "balanced",
    sensitivity: str = "medium",
) -> VideoVerdict:
    t0 = time.perf_counter()
    mode = mode if mode in MODES else "balanced"
    sensitivity = sensitivity if sensitivity in SENSITIVITY else "medium"
    _target, max_frames = MODES[mode]
    shift = SENSITIVITY[sensitivity]
    face_thr = float(np.clip(settings.FACE_VIDEO_THRESHOLD + shift, 0.05, 0.95))
    ai_thr = float(np.clip(settings.AI_VIDEO_THRESHOLD + shift, 0.05, 0.95))

    ai_available = bool(getattr(pipeline.ai_frame_detector, "is_loaded", False)) if pipeline.ai_frame_detector else False
    run_ai = ai_enabled and ai_available

    face_scores, ai_scores, series = [], [], []
    face_frames = []  # (sample index, [(box, swap_risk, quality_ok), ...]) for per-person tracking
    frames_read = 0
    if face_enabled or run_ai:
        for idx, img in sample_frames(path, max_frames):
            frames_read += 1
            r = pipeline.analyze_frame(img, face_enabled=face_enabled, ai_enabled=run_ai, explain=False)
            row = {"frame": idx, "cnn": r.cnn_score, "freq": r.frequency_artifact_score,
                   "blend": r.blending_score, "spatial": r.spatial_artifact_score,
                   "clip_face": r.ai_generated_score, "faces": r.faces_detected, "quality_ok": r.quality_valid}
            if face_enabled and r.face_boxes:
                face_frames.append((frames_read, list(zip(r.face_boxes, r.face_swap_risks, r.face_quality_ok))))
            # Face evidence only from quality-valid frames that actually contain a face
            if face_enabled and r.faces_detected > 0 and r.quality_valid:
                face_scores.append(r.face_swap_risk)
                row["face"] = r.face_swap_risk
            if run_ai and r.ai_frame_score is not None:
                ai_scores.append(r.ai_frame_score)
                row["ai"] = r.ai_frame_score
            series.append(row)

    face_ev = _evidence(face_scores, face_thr, face_enabled,
                        note="" if face_enabled else "disabled", agg=settings.FACE_VIDEO_AGG)
    if face_enabled and settings.FACE_TRACKING:
        face_ev = track_evidence(face_frames, face_thr, settings.FACE_VIDEO_AGG) or face_ev
    ai_ev = _evidence(ai_scores, ai_thr, ai_enabled, available=ai_available,
                      note="disabled" if not ai_enabled else
                      ("AI probe not trained/loaded (run training/train_ai_probe.py)" if not ai_available else ""))

    # Enough evidence from at least one active detector?
    face_ok = face_enabled and face_ev.valid_frames >= settings.MIN_VALID_FRAMES
    ai_ok = run_ai and ai_ev.valid_frames >= settings.MIN_VALID_FRAMES

    if face_ok and face_ev.flagged and (not ai_ok or (face_ev.score or 0) >= (ai_ev.score or 0) or not ai_ev.flagged):
        state, headline, conf = "FACE_DEEPFAKE", "Potential Face Deepfake", face_ev.score
    elif ai_ok and ai_ev.flagged:
        state, headline, conf = "AI_GENERATED", "Potential AI-Generated Video", ai_ev.score
    elif face_ok or ai_ok:
        # Authentic only for the detectors that actually had evidence; confidence = weakest active detector
        active = [e.score for e, ok in ((face_ev, face_ok), (ai_ev, ai_ok)) if ok]
        checked = " + ".join(n for n, ok in (("face", face_ok), ("AI-generated", ai_ok)) if ok)
        state, headline, conf = "AUTHENTIC", f"No manipulation detected ({checked} check)", None
    else:
        state, headline, conf = "INSUFFICIENT", "Unable to Determine — insufficient evidence", None

    logger.info(f"Video analyzed: {state} conf={conf} face={face_ev.score}({face_ev.valid_frames}) "
                f"ai={ai_ev.score}({ai_ev.valid_frames}) frames={frames_read}")
    return VideoVerdict(
        state=state, headline=headline, confidence=None if conf is None else round(float(conf), 4),
        face=face_ev, ai=ai_ev, frames_read=frames_read, mode=mode, sensitivity=sensitivity,
        latency_s=round(time.perf_counter() - t0, 2), series=series,
    )
