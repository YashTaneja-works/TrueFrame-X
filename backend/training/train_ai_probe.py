"""
train_ai_probe.py — Train the whole-frame "AI-generated video" probe (frozen CLIP + logistic regression).

Trains in minutes: frames -> frozen CLIP embeddings -> linear classifier. Frozen CLIP features are the
best-documented route to generalising across generators (Ojha et al. CVPR'23, Cozzolino et al. CVPRW'24).

Manifest CSV columns:
    path     video file (.mp4/.mov/.webm) or image file
    label    1 = AI-generated, 0 = authentic
    group    split key: account / generator / source video. Validation is split BY GROUP, never by frame.
    source   optional, e.g. "veo3", "kling", "ig_real_podcast" — printed per-source in the report
    split    optional train|val|test. If present it is used as-is (build it generator-disjoint: unseen generators in
             val/test). If absent, whole `group`s are split at random.

Make it representative: authentic = real Reels (people, scenery, screen-recorded UI-free is fine);
AI = Veo/Sora/Kling/Runway/Pika clips, AI-avatar reels. Keep generators/accounts disjoint between train and val.

Run (from backend/):
    python training/train_ai_probe.py --manifest ai_manifest.csv
    python training/train_ai_probe.py --manifest ai_manifest.csv --clip ViT-L-14 --frames 16
"""

import io
import sys
import hashlib
import random
import collections
from concurrent.futures import ThreadPoolExecutor
import argparse
from pathlib import Path
from datetime import datetime

import cv2
import joblib
import numpy as np
import pandas as pd
import torch
import open_clip
from PIL import Image, ImageFilter
from loguru import logger
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import roc_auc_score, roc_curve, balanced_accuracy_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from detection.ai_frame_detector import viewport_crop  # noqa: E402

VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv", ".avi"}


def read_frames(path: str, n: int):
    if Path(path).suffix.lower() not in VIDEO_EXT:
        return [Image.open(path).convert("RGB")]
    cap = cv2.VideoCapture(path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total <= 0:
        return []
    frames = []
    for i in np.linspace(int(total * 0.05), max(int(total * 0.95) - 1, 0), n, dtype=int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, bgr = cap.read()
        if ok:
            frames.append(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
    cap.release()
    return frames


def normalize_res(img: Image.Image, short_side: int) -> Image.Image:
    """Give real and AI clips the same pixel scale so resolution cannot be used as a shortcut."""
    if not short_side:
        return img
    w, h = img.size
    s = short_side / min(w, h)
    return img.resize((max(2, round(w * s)), max(2, round(h * s))), Image.LANCZOS)


def degrade(img: Image.Image) -> Image.Image:
    """Re-upload chain: downscale/upscale, optional blur, 1-2 JPEG passes."""
    w, h = img.size
    s = random.uniform(0.45, 0.9)
    img = img.resize((max(64, int(w * s)), max(64, int(h * s))), Image.BILINEAR).resize((w, h), Image.BILINEAR)
    if random.random() < 0.3:
        img = img.filter(ImageFilter.GaussianBlur(random.uniform(0.4, 1.2)))
    for _ in range(random.choice([1, 2])):
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=random.randint(35, 90))
        img = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    return img


@torch.no_grad()
def embed(model, preprocess, imgs, device, bs=32):
    out = []
    for i in range(0, len(imgs), bs):
        x = torch.stack([preprocess(viewport_crop(im)) for im in imgs[i:i + bs]]).to(device)
        f = model.encode_image(x)
        out.append((f / f.norm(dim=-1, keepdim=True)).float().cpu().numpy())
    return np.concatenate(out) if out else np.zeros((0, 1))


def tpr_at_fpr(y, p, target=0.05):
    fpr, tpr, thr = roc_curve(y, p)
    i = np.where(fpr <= target)[0][-1]
    return float(tpr[i]), float(min(thr[i], 1.0))


def clip_level(y, p, vids):
    df = pd.DataFrame({"y": y, "p": p, "v": vids}).groupby("v").agg(y=("y", "first"), p=("p", "median"))
    return df["y"].values, df["p"].values


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--clip", default="ViT-B-16", help="open_clip model name (ViT-L-14 is stronger, slower, needs a download)")
    ap.add_argument("--pretrained", default="openai")
    ap.add_argument("--frames", type=int, default=12, help="frames sampled per video")
    ap.add_argument("--val-frac", type=float, default=0.25)
    ap.add_argument("--cache", default=str(Path(__file__).resolve().parent.parent.parent / "datasets" / "_feat_cache"),
                    help="per-video embedding cache; re-runs only compute new videos")
    ap.add_argument("--reel-weight", type=float, default=5.0,
                    help="sample weight for real Instagram Reels (source starts with socialdf_real/own_real): they are the target domain")
    ap.add_argument("--kahani-weight", type=float, default=3.0,
                    help="sample weight for the AI-drama Shorts (source starts with kahani): few clips, new style")
    ap.add_argument("--compare", default=None, help="older probe .joblib: also report its test detection rates at the same fixed threshold")
    ap.add_argument("--workers", type=int, default=6, help="CPU threads for video decoding/augmentation")
    ap.add_argument("--normalize", type=int, default=480, help="resize every frame to this short side (0 = off)")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "models" / "ai_frame_probe_v1.joblib"))
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    random.seed(args.seed); np.random.seed(args.seed)

    df = pd.read_csv(args.manifest)
    if "source" not in df:
        df["source"] = df["group"]
    if df["label"].nunique() < 2:
        sys.exit("Manifest needs both authentic (0) and AI (1) rows.")

    if "split" in df.columns:
        logger.info("using the split column from the manifest")
    else:
        gss = GroupShuffleSplit(n_splits=1, test_size=args.val_frac, random_state=args.seed)
        _, va_idx = next(gss.split(df, df["label"], groups=df["group"]))
        df["split"] = "train"
        df.loc[df.index[va_idx], "split"] = "val"
    for sp in ("train", "val"):
        for lab in (0, 1):
            if df[(df.split == sp) & (df.label == lab)].empty:
                sys.exit(f"No label-{lab} rows in split '{sp}'; add more distinct groups/sources.")
    logger.info("videos per (split,label): " + str(df.groupby(["split", "label"]).size().to_dict()))

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, _, preprocess = open_clip.create_model_and_transforms(args.clip, pretrained=args.pretrained)
    model = model.eval().to(device)

    rec = []   # one record per frame embedding

    def prepare(r):
        """CPU work (decode, resize, degrade) for one video; runs in worker threads so the GPU stays busy."""
        try:
            frames = [normalize_res(f, args.normalize) for f in read_frames(r.path, args.frames)]
        except Exception as e:
            return r, None, f"skip {r.path}: {e}"
        if not frames:
            return r, None, f"no frames: {r.path}"
        # train: clean + degraded copy.  val: degraded ("re-uploaded").  test: both.
        views = {"train": [("clean", frames), ("deg", [degrade(f) for f in frames])],
                 "val": [("deg", [degrade(f) for f in frames])],
                 "test": [("clean", frames), ("deg", [degrade(f) for f in frames])]}[r.split]
        return r, views, None

    cache_dir = Path(args.cache)
    cache_dir.mkdir(parents=True, exist_ok=True)

    def cache_path(r):
        key = f"{r.path}|{r.split}|{args.frames}|{args.normalize}|{args.clip}|{args.pretrained}"
        return cache_dir / (hashlib.md5(key.encode()).hexdigest() + ".npz")

    rows_all = list(df.itertuples())
    rows = []
    for r in rows_all:
        cp = cache_path(r)
        if cp.exists():
            z = np.load(cp, allow_pickle=False)
            for emb, tg in zip(z["X"].astype(np.float32), z["tags"]):
                rec.append((emb, r.label, r.path, r.split, str(tg), getattr(r, "source", "")))
        else:
            rows.append(r)
    logger.info(f"{len(rows_all) - len(rows)} videos from cache, {len(rows)} to compute")

    window = collections.deque()
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        it = iter(rows)
        for _ in range(args.workers * 3):
            nxt = next(it, None)
            if nxt is not None:
                window.append(ex.submit(prepare, nxt))
        done = 0
        while window:
            r, views, err = window.popleft().result()
            nxt = next(it, None)
            if nxt is not None:
                window.append(ex.submit(prepare, nxt))
            if err:
                logger.warning(err)
                continue
            embs, tags_ = [], []
            for tag_, v in views:
                e = embed(model, preprocess, v, device)
                embs.append(e); tags_ += [tag_] * len(e)
            E = np.concatenate(embs)
            np.savez_compressed(cache_path(r), X=E.astype(np.float16), tags=np.array(tags_))
            for emb, tg in zip(E, tags_):
                rec.append((emb, r.label, r.path, r.split, tg, getattr(r, "source", "")))
            done += 1
            if done % 100 == 0:
                logger.info(f"embedded {done}/{len(rows)} new videos")

    X = np.stack([x[0] for x in rec]); y = np.array([x[1] for x in rec]); vid = np.array([x[2] for x in rec])
    split = np.array([x[3] for x in rec]); tag = np.array([x[4] for x in rec]); src = np.array([x[5] for x in rec])
    tr, va, te = split == "train", split == "val", split == "test"
    logger.info(f"frames: train {int(tr.sum())} val {int(va.sum())} test {int(te.sum())}")

    sw = np.array([args.reel_weight if str(s_).startswith(("socialdf_real", "own_real"))
                   else args.kahani_weight if str(s_).startswith("kahani") else 1.0 for s_ in src])
    best = None
    for C in (0.05, 0.2, 1.0, 5.0):
        clf = LogisticRegression(C=C, max_iter=3000, class_weight="balanced").fit(X[tr], y[tr], sample_weight=sw[tr])
        auc = roc_auc_score(y[va], clf.predict_proba(X[va])[:, 1])
        logger.info(f"C={C}: val frame AUC={auc:.4f}")
        if best is None or auc > best[0]:
            best = (auc, C, clf)
    auc, C, clf = best
    p_va = clf.predict_proba(X[va])[:, 1]
    cy, cp = clip_level(y[va], p_va, vid[va])
    tpr5, thr5 = tpr_at_fpr(y[va], p_va)
    metrics = {
        "val_frame_auc": float(auc), "val_clip_auc": float(roc_auc_score(cy, cp)) if len(np.unique(cy)) > 1 else float("nan"),
        "val_frame_tpr@5%fpr": tpr5, "thr@5%fpr": thr5, "C": C, "n_val_clips": int(len(cy)),
    }
    logger.info(f"VALIDATION (unseen groups/generators, re-uploaded look): {metrics}")

    if te.any() and len(np.unique(y[te])) > 1:
        p_te = clf.predict_proba(X[te])[:, 1]
        for t in ("clean", "deg"):
            m = te & (tag == t)
            if not m.any():
                continue
            pm = clf.predict_proba(X[m])[:, 1]
            cy_t, cp_t = clip_level(y[m], pm, vid[m])
            metrics[f"test_{t}_clip_auc"] = float(roc_auc_score(cy_t, cp_t))
            metrics[f"test_{t}_clip_bal_acc@val_thr"] = float(balanced_accuracy_score(cy_t, cp_t >= thr5))
            logger.info(f"TEST [{t}] clip AUC={metrics[f'test_{t}_clip_auc']:.4f} "
                        f"bal.acc @ val-threshold {thr5:.3f} = {metrics[f'test_{t}_clip_bal_acc@val_thr']:.4f}")
        # per-source breakdown on the test split (degraded view): detection rate for fakes / false-alarm rate for reals
        m = te & (tag == "deg")
        for sname in sorted(set(src[m])):
            mm = m & (src == sname)
            cy_s, cp_s = clip_level(y[mm], clf.predict_proba(X[mm])[:, 1], vid[mm])
            kind = "fake-detected" if cy_s[0] == 1 else "real-flagged"
            logger.info(f"  test source {sname:<42} clips={len(cy_s):<4} {kind} @thr {thr5:.2f}: {np.mean(cp_s >= thr5):.1%}")
            metrics[f"test_src[{sname}]"] = float(np.mean(cp_s >= thr5))

        if args.compare:
            old = joblib.load(args.compare)["model"]
            logger.info("OLD vs NEW on the test split, degraded view, clip-level score >= 0.80 (production AI_FRAME_THRESHOLD):")
            for sname in sorted(set(src[m])):
                mm = m & (src == sname)
                cy_o, cp_o = clip_level(y[mm], old.predict_proba(X[mm])[:, 1], vid[mm])
                cy_n, cp_n = clip_level(y[mm], clf.predict_proba(X[mm])[:, 1], vid[mm])
                kind = "fake-detected" if cy_n[0] == 1 else "real-flagged"
                logger.info(f"  {sname:<42} clips={len(cy_n):<4} {kind}: old {np.mean(cp_o >= 0.8):.1%} -> new {np.mean(cp_n >= 0.8):.1%}")

    # Final model: refit on train+val (test stays unseen); metrics above are from the train-only fit.
    tv = tr | va
    final = LogisticRegression(C=C, max_iter=3000, class_weight="balanced").fit(X[tv], y[tv], sample_weight=sw[tv])
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({
        "model": final, "clip_model_name": args.clip, "clip_pretrained": args.pretrained,
        "view": "viewport_crop", "normalize": args.normalize, "val_metrics": metrics, "n_videos": int(len(df)),
        "sources": sorted(df["source"].astype(str).unique().tolist()), "timestamp": datetime.now().isoformat(),
    }, args.out)
    logger.info(f"saved {args.out}. Suggested DETECTION_THRESHOLD for this branch (5% FPR): {thr5:.3f}")


if __name__ == "__main__":
    main()
