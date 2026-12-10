"""
calibrate_face_ft.py — Pick the operating threshold of models/face_clip_ft.pt on VAL videos (never test) and show the
trade-off on held-out TEST videos. The training-time threshold (5% FPR over the pooled VAL set) is dominated by
FakeAVCeleb-style clips and turned out very strict on FF++; here real-video FPR is measured per source (FF++, DFDC)
and averaged, so each benchmark counts equally.

    python -I training/calibrate_face_ft.py                 # report only
    python -I training/calibrate_face_ft.py --set-fpr 0.10  # also write that threshold into the checkpoint
"""

import sys
import argparse
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from training.face_data import collect  # noqa: E402
from training.train_face_clip import video_level  # noqa: E402
from detection.face_clip_detector import FaceCLIPDetector, DEFAULT_CKPT  # noqa: E402


def scores(det, paths, bs=128):
    out = []
    for i in range(0, len(paths), bs):
        out += det.predict([Image.open(p) for p in paths[i:i + bs]])
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set-fpr", type=float, default=None)
    args = ap.parse_args()
    det = FaceCLIPDetector()
    rows = collect(("ff", "dfdc", "sdf"))
    src = np.array([r[3] for r in rows]); split = np.array([r[4] for r in rows])
    res = {}
    for sp in ("val", "test"):
        for s in ("ff", "dfdc", "sdf"):
            m = (src == s) & (split == sp)
            if not m.any():
                continue
            idx = np.where(m)[0]
            p = scores(det, [rows[i][0] for i in idx])
            vy, vp = video_level([rows[i][2] for i in idx], [rows[i][1] for i in idx], p)
            res[(sp, s)] = (vy, vp)
            logger.info(f"{sp} {s}: {len(vy)} videos")

    def fpr_at(t):  # mean real-video FPR over FF++ and DFDC on VAL
        return np.mean([np.mean(res[("val", s)][1][res[("val", s)][0] == 0] >= t) for s in ("ff", "dfdc")])

    grid = np.linspace(0.05, 0.99, 189)
    chosen = {}
    for target in (0.03, 0.05, 0.10, 0.15):
        t = min((g for g in grid if fpr_at(g) <= target), default=0.99)
        chosen[target] = t
        line = [f"val-FPR<={target:.0%}: thr={t:.3f}"]
        for s in ("ff", "dfdc", "sdf"):
            vy, vp = res[("test", s)]
            fl = vp >= t
            line.append(f"TEST {s}: real flagged {np.mean(fl[vy == 0]):.1%}, fakes caught {np.mean(fl[vy == 1]):.1%}, "
                        f"bal.acc {0.5 * (np.mean(~fl[vy == 0]) + np.mean(fl[vy == 1])):.1%}")
        logger.info(" | ".join(line))
    logger.info(f"current checkpoint thr={det.thr:.3f}")

    if args.set_fpr is not None:
        t = chosen.get(args.set_fpr) or min((g for g in grid if fpr_at(g) <= args.set_fpr), default=0.99)
        ck = torch.load(DEFAULT_CKPT, map_location="cpu", weights_only=False)
        ck["thr_train"] = ck.get("thr_train", ck["thr"])
        ck["thr"] = float(t)
        ck["thr_note"] = f"mean FF++/DFDC real-video FPR <= {args.set_fpr:.0%} on VAL (calibrate_face_ft.py)"
        torch.save(ck, DEFAULT_CKPT)
        logger.info(f"wrote thr={t:.3f} into {DEFAULT_CKPT}")


if __name__ == "__main__":
    main()
