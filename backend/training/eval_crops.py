"""
eval_crops.py — Score one or more checkpoints on a held-out folder of face crops (real/ fake/), per VIDEO.

    python training/eval_crops.py --crops ../datasets/face_crops_test \
        --ckpt models/deepfake_efficientnet_b4.pth models/deepfake_efficientnet_b4_reels.pth

Crop file names are <video_id>_fNNNNN.jpg; scores are aggregated per video (median) so frames from one
video never count twice. Prints frame- and video-level AUC, balanced accuracy at 0.5, and TPR at 5% FPR.
"""

import sys
import argparse
from pathlib import Path
from collections import defaultdict

import cv2
import numpy as np
import torch
from sklearn.metrics import roc_auc_score, roc_curve, balanced_accuracy_score
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import settings, get_device  # noqa: E402
from detection.deepfake_model import EfficientNetDeepfakeClassifier  # noqa: E402

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def load(path, device):
    m = EfficientNetDeepfakeClassifier(pretrained=False)
    ck = torch.load(path, map_location="cpu", weights_only=True)
    m.load_state_dict(ck.get("model_state_dict", ck), strict=True)
    return m.to(device).eval()


@torch.no_grad()
def score(model, files, device, bs=32):
    out = []
    for i in range(0, len(files), bs):
        x = np.stack([(cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255 - MEAN) / STD
                      for f in files[i:i + bs]])
        out += model(torch.from_numpy(x).permute(0, 3, 1, 2).to(device)).squeeze(1).float().cpu().tolist()
    return np.array(out)


def report(name, y, p, vids):
    fpr, tpr, _ = roc_curve(y, p)
    frame = {"frame_auc": roc_auc_score(y, p), "tpr@5%fpr": float(tpr[np.where(fpr <= 0.05)[0][-1]])}
    g = defaultdict(list)
    for yy, pp, v in zip(y, p, vids):
        g[v].append((yy, pp))
    vy = np.array([x[0][0] for x in g.values()])
    vp = np.array([np.median([t[1] for t in x]) for x in g.values()])
    res = {**frame, "video_auc": roc_auc_score(vy, vp), "video_bal_acc@0.5": balanced_accuracy_score(vy, vp >= 0.5),
           "n_videos": len(vy), "real_flag_rate@0.5": float(np.mean(vp[vy == 0] >= 0.5)),
           "fake_detect_rate@0.5": float(np.mean(vp[vy == 1] >= 0.5))}
    logger.info(f"{name}: " + " | ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in res.items()))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crops", required=True)
    ap.add_argument("--ckpt", nargs="+", required=True)
    args = ap.parse_args()
    device = torch.device(get_device())
    files, y = [], []
    for name, lab in (("real", 0), ("fake", 1)):
        fs = sorted((Path(args.crops) / name).glob("*.jpg"))
        files += fs; y += [lab] * len(fs)
    y = np.array(y)
    vids = [f.stem.rsplit("_f", 1)[0] for f in files]
    logger.info(f"{len(files)} crops, {len(set(vids))} videos ({int((y == 0).sum())} real / {int((y == 1).sum())} fake frames)")
    for c in args.ckpt:
        report(Path(c).name, y, score(load(c, device), files, device), vids)


if __name__ == "__main__":
    main()
