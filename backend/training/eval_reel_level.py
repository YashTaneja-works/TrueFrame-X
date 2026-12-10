"""
eval_reel_level.py â€” Clip-level (reel-level) accuracy of a face checkpoint, and the operating point to deploy.

The app decides per reel from the majority of its clean frames, so this measures exactly that: every video's crops are scored
(with the production TTA), then a reel is called FAKE when >= RATIO of its frames have raw probability >= THR. THR and RATIO
are chosen on VAL videos (max balanced accuracy over the social-like sources) and reported on TEST videos, per source.

    python -I training/eval_reel_level.py --ckpt face_clip_ft_l14_v6.1.pt --sources own chan reels kin cdf ff dfdc
    python -I training/eval_reel_level.py --ckpt face_clip_ft_l14_v6.1.pt --write   # store thr in <models>/<ckpt> "thr"
Scores are cached in datasets/_eval_cache/reel_<ckpt>.npz so re-runs only redo the sweep.
"""

import sys
import argparse
from pathlib import Path
from collections import defaultdict

import numpy as np
import torch
from PIL import Image
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from training.face_data import collect, ROOT  # noqa: E402
from detection.face_clip_detector import FaceCLIPDetector  # noqa: E402

SOCIAL = ("own", "chan", "reels", "kin")   # sources that look like what the phone sends


def score_all(det, paths, bs=32):
    out = []
    for i in range(0, len(paths), bs):
        out += det.predict([Image.open(p).convert("RGB") for p in paths[i:i + bs]])
    return np.array(out, np.float32)


def video_table(rows, scores):
    """-> {(src, split, video): (label, np.array(frame probs))}"""
    d = defaultdict(list)
    for (path, lab, vid, src, split), s in zip(rows, scores):
        d[(src, split, vid, lab)].append(s)
    return {(k[0], k[1], k[2]): (k[3], np.array(v)) for k, v in d.items()}


def call(frames, thr, ratio):
    return float((frames >= thr).mean()) >= ratio


def metrics(vt, srcs, split, thr, ratio):
    """pooled over the given sources: per-class recall, balanced accuracy"""
    tp = fn = tn = fp = 0
    for (s, sp, _), (lab, fr) in vt.items():
        if s not in srcs or sp != split:
            continue
        pred = call(fr, thr, ratio)
        if lab == 1:
            tp += pred; fn += not pred
        else:
            fp += pred; tn += not pred
    tpr = tp / max(tp + fn, 1); tnr = tn / max(tn + fp, 1)
    return tpr, tnr, (tpr + tnr) / 2, tp + fn, tn + fp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default=None, help="file in backend/models (default: settings.FACE_CLIP_CKPT)")
    ap.add_argument("--sources", nargs="+", default=["own", "chan", "reels", "kin", "cdf", "ff"])
    ap.add_argument("--max-frames", type=int, default=12, help="frames scored per video")
    ap.add_argument("--max-videos", type=int, default=400, help="videos scored per (source, split, label)")
    ap.add_argument("--write", action="store_true", help="write the chosen threshold into the checkpoint")
    ap.add_argument("--min-real", type=float, default=0.80, help="require this real-reel recall on VAL when choosing the point")
    args = ap.parse_args()

    models = Path(__file__).resolve().parent.parent / "models"
    ckpt = models / args.ckpt if args.ckpt else None
    det = FaceCLIPDetector(str(ckpt) if ckpt else None)
    name = (ckpt or det.ckpt_path).stem
    cache = ROOT / "_eval_cache" / f"reel_{name}.npz"
    cache.parent.mkdir(exist_ok=True)

    rows = [r for r in collect(tuple(args.sources)) if r[4] in ("val", "test")]
    keep, seen = [], defaultdict(lambda: defaultdict(int))
    per_vid = defaultdict(int)
    by_cell = defaultdict(set)
    for r in rows:
        by_cell[(r[3], r[4], r[1])].add(r[2])
    allowed = {k: set(sorted(v)[:args.max_videos]) for k, v in by_cell.items()}
    for r in rows:
        if r[2] in allowed[(r[3], r[4], r[1])] and per_vid[r[2]] < args.max_frames:
            per_vid[r[2]] += 1
            keep.append(r)
    logger.info(f"{len(keep)} crops over {len(per_vid)} videos")

    old = dict(np.load(cache, allow_pickle=True)) if cache.exists() else {}
    cached = dict(zip(old.get("paths", []), old.get("scores", [])))
    todo = [r for r in keep if r[0] not in cached]
    if todo:
        sc = score_all(det, [r[0] for r in todo])
        cached.update(zip([r[0] for r in todo], sc))
        np.savez(cache, paths=np.array(list(cached)), scores=np.array(list(cached.values()), np.float32))
    vt = video_table(keep, np.array([cached[r[0]] for r in keep]))

    grid_t = np.round(np.linspace(0.2, 0.9, 36), 3)
    grid_r = (0.3, 0.4, 0.5, 0.6)
    srcs = [s for s in SOCIAL if s in args.sources]
    best = None
    for t in grid_t:
        for r in grid_r:
            tpr, tnr, bal, nf, nr = metrics(vt, srcs, "val", t, r)
            if tnr >= args.min_real and (best is None or bal > best[0]):
                best = (bal, t, r, tpr, tnr)
    if best is None:   # nothing reaches min-real: fall back to the best balanced point
        for t in grid_t:
            for r in grid_r:
                tpr, tnr, bal, *_ = metrics(vt, srcs, "val", t, r)
                if best is None or bal > best[0]:
                    best = (bal, t, r, tpr, tnr)
    _, thr, ratio, vtpr, vtnr = best
    print(f"\nchosen on VAL social ({'+'.join(srcs)}): THR={thr:.3f} RATIO={ratio:.2f} -> fake caught {vtpr:.1%}, real kept {vtnr:.1%}")

    print(f"\nREEL-LEVEL at THR={thr:.3f} RATIO={ratio:.2f}")
    print(f"{'source':8s} {'split':5s} {'fake':>10s} {'real':>10s} {'acc':>7s} {'bal':>7s}")
    for split in ("val", "test"):
        for s in args.sources + ["SOCIAL"]:
            ss = srcs if s == "SOCIAL" else [s]
            tpr, tnr, bal, nf, nr = metrics(vt, ss, split, thr, ratio)
            if nf + nr == 0:
                continue
            acc = (tpr * nf + tnr * nr) / (nf + nr)
            f = f"{tpr:.0%} ({nf})" if nf else "-"
            r_ = f"{tnr:.0%} ({nr})" if nr else "-"
            print(f"{s:8s} {split:5s} {f:>10s} {r_:>10s} {acc:7.1%} {bal:7.1%}")

    if args.write and ckpt:
        ck = torch.load(ckpt, map_location="cpu", weights_only=False)
        ck["thr"] = float(thr); ck["reel_ratio"] = float(ratio)
        torch.save(ck, ckpt)
        print(f"wrote thr={thr:.3f} into {ckpt.name}; set FACE_CLIP_THR={thr:.3f}, REEL_FAKE_RATIO={ratio:.2f} in config.py")


if __name__ == "__main__":
    main()
