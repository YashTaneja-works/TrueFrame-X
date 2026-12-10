"""
face_tracks.py — Link the faces found in sampled video frames into per-person tracks.

Frames are sampled up to ~1 s apart, so faces can move a lot between samples: a face joins a track when its box
overlaps the track's last box (IoU) or its centre is close relative to the face size and the size is similar.
Shot cuts simply start new tracks. Used by video_analyzer when settings.FACE_TRACKING is on, so each person in a
multi-person clip is judged on their own frames instead of a per-frame max/primary face.
"""

from dataclasses import dataclass, field
from typing import List, Sequence, Tuple

Box = Sequence[float]  # x1, y1, x2, y2


@dataclass
class Track:
    last_box: Box
    last_frame: int
    scores: List[float] = field(default_factory=list)       # quality-valid face scores only
    frames: List[int] = field(default_factory=list)


def _iou(a: Box, b: Box) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def _similar(a: Box, b: Box) -> float:
    """Match strength in [0, 1]; 0 = not the same face."""
    iou = _iou(a, b)
    if iou >= 0.2:
        return 1.0 + iou
    wa, ha, wb, hb = a[2] - a[0], a[3] - a[1], b[2] - b[0], b[3] - b[1]
    if min(wa, ha, wb, hb) <= 0:
        return 0.0
    ratio = (wa * ha) / (wb * hb)
    if not 0.5 <= ratio <= 2.0:
        return 0.0
    dx = (a[0] + a[2] - b[0] - b[2]) / 2
    dy = (a[1] + a[3] - b[1] - b[3]) / 2
    dist = (dx * dx + dy * dy) ** 0.5 / max(wa, ha, wb, hb)
    return 1.0 - dist if dist <= 0.75 else 0.0


def build_tracks(frames: Sequence[Tuple[int, Sequence[Tuple[Box, float, bool]]]], max_gap: int = 3) -> List[Track]:
    """frames: [(sample_index, [(box, score, quality_ok), ...]), ...] in time order.
    max_gap: a track that has not been seen for this many samples is closed."""
    open_tracks: List[Track] = []
    done: List[Track] = []
    for t, faces in frames:
        still = []
        for tr in open_tracks:
            (still if t - tr.last_frame <= max_gap else done).append(tr)
        open_tracks = still
        # greedy: strongest face/track pairs first, one face per track per frame
        pairs = sorted(((_similar(box, tr.last_box), fi, ti)
                        for fi, (box, _, _) in enumerate(faces) for ti, tr in enumerate(open_tracks)), reverse=True)
        used_f, used_t, assign = set(), set(), {}
        for strength, fi, ti in pairs:
            if strength <= 0 or fi in used_f or ti in used_t:
                continue
            used_f.add(fi); used_t.add(ti); assign[fi] = ti
        for fi, (box, score, ok) in enumerate(faces):
            if fi in assign:
                tr = open_tracks[assign[fi]]
            else:
                tr = Track(last_box=box, last_frame=t)
                open_tracks.append(tr)
            tr.last_box, tr.last_frame = box, t
            tr.frames.append(t)
            if ok:
                tr.scores.append(float(score))
    return done + open_tracks
