"""
phone_check.py — Score the clips the user marked wrong in the app (backend/data/feedback/{real,fake}/{video,photo}/) with a
face checkpoint, using the production face detector/crop. Prints per-clip fake-frame ratio at the checkpoint's threshold.

    python -I training/phone_check.py --ckpt face_clip_ft_l14_v6.pt --thr 0.65
"""

import sys
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from detection.face_detector import get_face_detector  # noqa: E402
from detection.face_clip_detector import FaceCLIPDetector  # noqa: E402

FB = Path(__file__).resolve().parent.parent / "data" / "feedback"


def frames(path, fps=1.0):
    if path.suffix.lower() in (".jpg", ".png"):
        yield Image.open(path).convert("RGB")
        return
    cap = cv2.VideoCapture(str(path))
    step = max(1, int(round((cap.get(cv2.CAP_PROP_FPS) or 30) / fps)))
    i = 0
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        if i % step == 0:
            yield Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        i += 1
    cap.release()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--thr", type=float, default=None, help="raw-probability threshold (default: checkpoint's thr)")
    args = ap.parse_args()
    models = Path(__file__).resolve().parent.parent / "models"
    det = FaceCLIPDetector(str(models / args.ckpt) if args.ckpt else None)
    thr = args.thr if args.thr is not None else det.thr
    fd = get_face_detector()
    seen = set()
    print(f"threshold {thr:.3f}")
    for label in ("fake", "real"):
        for p in sorted(FB.glob(f"{label}/*/*")):
            key = p.stat().st_size
            if key in seen:   # the same clip was saved several times
                continue
            seen.add(key)
            probs = []
            for img in frames(p):
                _, _, _, crops = fd.detect(img, max_faces=1)
                if crops:
                    probs += det.predict([Image.fromarray(crops[0])])
            if not probs:
                print(f"{label:4s} {p.name}: no face"); continue
            a = np.array(probs)
            print(f"{label:4s} {p.parent.name:5s} {p.name[:28]:28s} frames={len(a):3d} mean={a.mean():.2f} "
                  f"median={np.median(a):.2f} flagged={np.mean(a >= thr):.0%}  -> {'FAKE' if np.mean(a >= thr) >= 0.5 else 'REAL'}")


if __name__ == "__main__":
    main()
