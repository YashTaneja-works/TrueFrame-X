"""
train_face_clip.py — Face-deepfake detector on frozen CLIP embeddings of face crops (linear probe).

Why: on held-out FF++ videos a CLIP probe beat the fine-tuned EfficientNet-B4 (video AUC 0.84 vs 0.72) and takes minutes
to train. Embeddings are cached per image set, so adding data / changing the classifier is cheap.

    python training/train_face_clip.py --clip ViT-B-16
    python training/train_face_clip.py --clip ViT-L-14 --pretrained openai        # stronger, ~4x slower to embed

Reports VIDEO-level AUC / balanced accuracy / TPR at 5% FPR on each held-out test set separately (ff, dfdc, fav), then all
together, plus zero-shot SocialDF. The threshold is chosen on the VAL split (5% FPR) — never on test.
Saves models/face_clip_probe.joblib  {"model", "clip_model_name", "clip_pretrained", "thr", "metrics", ...}
"""

import sys
import hashlib
import argparse
from pathlib import Path
from collections import defaultdict
from datetime import datetime

import joblib
import numpy as np
import torch
import open_clip
from PIL import Image
from loguru import logger
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve, balanced_accuracy_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from training.face_data import collect, ROOT  # noqa: E402


@torch.no_grad()
def embed_files(paths, model, preprocess, device, cache_dir, tag, bs=64):
    """Embeddings with a per-file-set npz cache (keyed by the list of paths)."""
    key = hashlib.md5((tag + "|" + "|".join(paths)).encode()).hexdigest()
    cp = cache_dir / f"{key}.npy"
    if cp.exists():
        return np.load(cp)
    out = []
    for i in range(0, len(paths), bs):
        x = torch.stack([preprocess(Image.open(p).convert("RGB")) for p in paths[i:i + bs]]).to(device)
        f = model.encode_image(x)
        out.append((f / f.norm(dim=-1, keepdim=True)).float().cpu().numpy())
        if (i // bs) % 50 == 0:
            logger.info(f"  embedded {i}/{len(paths)}")
    E = np.concatenate(out)
    np.save(cp, E)
    return E


def video_level(vids, y, p):
    g = defaultdict(list)
    for v, yy, pp in zip(vids, y, p):
        g[v].append((yy, pp))
    vy = np.array([t[0][0] for t in g.values()])
    vp = np.array([np.median([q[1] for q in t]) for t in g.values()])
    return vy, vp


def summarize(name, vids, y, p, thr):
    vy, vp = video_level(vids, y, p)
    if len(set(vy)) < 2:
        logger.info(f"{name}: only one class present ({len(vy)} videos)")
        return {}
    fpr, tpr, _ = roc_curve(vy, vp)
    m = {"videos": len(vy), "auc": roc_auc_score(vy, vp), "bal_acc@thr": balanced_accuracy_score(vy, vp >= thr),
         "acc@thr": float(np.mean((vp >= thr) == vy)), "tpr@5%fpr": float(tpr[np.where(fpr <= 0.05)[0][-1]]),
         "real_flagged": float(np.mean(vp[vy == 0] >= thr)), "fake_caught": float(np.mean(vp[vy == 1] >= thr))}
    logger.info(f"{name:<12} " + " | ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in m.items()))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", default="ViT-B-16")
    ap.add_argument("--pretrained", default="openai")
    ap.add_argument("--sources", nargs="+", default=["ff", "dfdc", "fav"])
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "models" / "face_clip_probe.joblib"))
    args = ap.parse_args()

    rows = collect(tuple(args.sources) + ("sdf",))
    logger.info(f"{len(rows)} crops")
    paths = [r[0] for r in rows]
    y = np.array([r[1] for r in rows]); vid = np.array([r[2] for r in rows])
    src = np.array([r[3] for r in rows]); split = np.array([r[4] for r in rows])
    for s in args.sources:
        logger.info(f"{s}: " + ", ".join(f"{sp} real/fake={int(((src == s) & (split == sp) & (y == 0)).sum())}/{int(((src == s) & (split == sp) & (y == 1)).sum())}"
                                         for sp in ("train", "val", "test")))

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, _, pre = open_clip.create_model_and_transforms(args.clip, pretrained=args.pretrained)
    model = model.eval().to(device)
    cache = ROOT / "_feat_cache_face"
    cache.mkdir(exist_ok=True)
    E = embed_files(paths, model, pre, device, cache, f"{args.clip}|{args.pretrained}")

    tr, va = (split == "train") & (src != "sdf"), (split == "val") & (src != "sdf")
    # balance sources: weight each (source,label) cell equally so DFDC/FAV (fake-heavy) do not dominate
    w = np.ones(len(y))
    for s in args.sources:
        for lab in (0, 1):
            m = tr & (src == s) & (y == lab)
            if m.any():
                w[m] = 1.0 / m.sum()
    w = w / w[tr].mean()
    best = None
    for C in (0.3, 1.0, 5.0, 20.0):
        clf = LogisticRegression(C=C, max_iter=4000, class_weight="balanced").fit(E[tr], y[tr], sample_weight=w[tr])
        vy, vp = video_level(vid[va], y[va], clf.predict_proba(E[va])[:, 1])
        auc = roc_auc_score(vy, vp)
        logger.info(f"C={C}: val video AUC={auc:.4f}")
        if best is None or auc > best[0]:
            best = (auc, C, clf)
    _, C, clf = best
    pv = clf.predict_proba(E[va])[:, 1]
    vy, vp = video_level(vid[va], y[va], pv)
    fpr, tpr, thr = roc_curve(vy, vp)
    thr5 = float(min(thr[np.where(fpr <= 0.05)[0][-1]], 0.999))
    logger.info(f"chosen C={C}; threshold at 5% FPR on VAL = {thr5:.3f}")

    metrics = {}
    p_all = clf.predict_proba(E)[:, 1]
    for s in args.sources + ["sdf"]:
        m = (src == s) & (split == "test")
        if m.any():
            metrics[s] = summarize(f"TEST {s}", vid[m], y[m], p_all[m], thr5)
    m = (split == "test") & (src != "sdf")
    metrics["all_test"] = summarize("TEST all", vid[m], y[m], p_all[m], thr5)

    tv = tr | va
    final = LogisticRegression(C=C, max_iter=4000, class_weight="balanced").fit(E[tv], y[tv], sample_weight=w[tv])
    joblib.dump({"model": final, "clip_model_name": args.clip, "clip_pretrained": args.pretrained, "thr": thr5,
                 "metrics": metrics, "sources": args.sources, "timestamp": datetime.now().isoformat()}, args.out)
    logger.info(f"saved {args.out}")


if __name__ == "__main__":
    main()
