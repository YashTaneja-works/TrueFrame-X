"""
eval_face_ensemble.py — Score several face_clip_ft checkpoints on VAL/TEST crops (FF++, DFDC, SocialDF), then compare
single models and probability-averaged ensembles at video level. Threshold per candidate = mean FF++/DFDC real-video FPR
<= 5% on VAL (never test). Per-checkpoint scores are cached in datasets/_feat_cache_face/ens_<name>.npy.

    python -I training/eval_face_ensemble.py face_clip_ft.pt face_clip_ft_l14.pt face_clip_ft_l14_ff32.pt
"""

import sys
import itertools
from pathlib import Path

import numpy as np
from PIL import Image
from loguru import logger
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from training.face_data import collect, ROOT  # noqa: E402
from training.train_face_clip import video_level  # noqa: E402
from detection.face_clip_detector import FaceCLIPDetector  # noqa: E402

MODELS = Path(__file__).resolve().parent.parent / "models"


def main():
    names = sys.argv[1:]
    rows = [r for r in collect(("ff", "dfdc", "sdf")) if r[4] in ("val", "test")]
    paths = [r[0] for r in rows]
    y = np.array([r[1] for r in rows]); vid = np.array([r[2] for r in rows])
    src = np.array([r[3] for r in rows]); split = np.array([r[4] for r in rows])
    P = {}
    for n in names:
        cp = ROOT / "_feat_cache_face" / f"ens_{Path(n).stem}_{len(paths)}.npy"
        if cp.exists():
            P[n] = np.load(cp)
            continue
        det = FaceCLIPDetector(str(MODELS / n))
        out = []
        for i in range(0, len(paths), 128):
            out += det.predict([Image.open(p) for p in paths[i:i + 128]])
        P[n] = np.array(out); np.save(cp, P[n])
        logger.info(f"scored {n}")

    def evaluate(label, p):
        vids = {}
        for sp in ("val", "test"):
            for s in ("ff", "dfdc", "sdf"):
                m = (split == sp) & (src == s)
                if m.any():
                    vids[(sp, s)] = video_level(vid[m], y[m], p[m])
        grid = np.linspace(0.02, 0.99, 195)
        fpr = lambda t: np.mean([np.mean(vids[("val", s)][1][vids[("val", s)][0] == 0] >= t) for s in ("ff", "dfdc")])
        t = min((g for g in grid if fpr(g) <= 0.05), default=0.99)
        parts = [f"{label:<40} thr={t:.2f}"]
        for s in ("ff", "dfdc", "sdf"):
            vy, vp = vids[("test", s)]
            fl = vp >= t
            parts.append(f"{s}: AUC {roc_auc_score(vy, vp):.3f} balacc {0.5 * (np.mean(~fl[vy == 0]) + np.mean(fl[vy == 1])):.1%} "
                         f"(FP {np.mean(fl[vy == 0]):.1%})")
        logger.info(" | ".join(parts))

    for k in range(1, len(names) + 1):
        for combo in itertools.combinations(names, k):
            evaluate(" + ".join(Path(c).stem.replace("face_clip_ft", "ft") for c in combo),
                     np.mean([P[c] for c in combo], axis=0))


if __name__ == "__main__":
    main()
