"""
eval_socialdf.py — Zero-shot face-model evaluation on SocialDF Instagram crops, broken down PER ACCOUNT.

Crops are named <account>__<shortcode>_fNNNNN.jpg under <crops>/{real,fake}/ (see extract_face_crops.py --out).
Neither checkpoint was trained on this data, so every video is a valid test sample.

    python training/eval_socialdf.py --crops ../datasets/sdf_crops --ckpt models/a.pth models/b.pth --thr 0.8
"""

import sys
import argparse
from pathlib import Path
from collections import defaultdict

import numpy as np
import torch
from sklearn.metrics import roc_auc_score
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import get_device  # noqa: E402
from training.eval_crops import load, score  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crops", required=True)
    ap.add_argument("--ckpt", nargs="+", required=True)
    ap.add_argument("--thr", type=float, default=0.8)
    args = ap.parse_args()
    device = torch.device(get_device())
    files, y = [], []
    for name, lab in (("real", 0), ("fake", 1)):
        fs = sorted((Path(args.crops) / name).glob("*.jpg"))
        files += fs
        y += [lab] * len(fs)
    vid = [f.stem.rsplit("_f", 1)[0] for f in files]
    acct = [v.split("__")[0] for v in vid]
    y = np.array(y)
    logger.info(f"{len(files)} crops, {len(set(vid))} videos")
    for c in args.ckpt:
        p = score(load(c, device), files, device)
        g = defaultdict(list)
        for yy, aa, v, pp in zip(y, acct, vid, p):
            g[v].append((yy, aa, pp))
        vy = np.array([x[0][0] for x in g.values()])
        va = np.array([x[0][1] for x in g.values()])
        vp = np.array([np.median([t[2] for t in x]) for x in g.values()])
        print(f"\n=== {Path(c).name}: {len(vy)} videos | AUC real-vs-fake = {roc_auc_score(vy, vp):.3f} | "
              f"flagged at {args.thr}: real {np.mean(vp[vy == 0] >= args.thr):.1%}, fake {np.mean(vp[vy == 1] >= args.thr):.1%}")
        for a in sorted(set(va)):
            m = va == a
            print(f"   {a:<28} {'FAKE' if vy[m][0] else 'real'}  videos={int(m.sum()):<4} flagged={np.mean(vp[m] >= args.thr):6.1%}  median score={np.median(vp[m]):.3f}")


if __name__ == "__main__":
    main()
