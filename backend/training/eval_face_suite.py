"""
eval_face_suite.py — One evaluation for the face-deepfake model. Every experiment in HANDOFF §11A is judged with this.

For a checkpoint it prints, on the held-out TEST splits only (video level, identity-clean):
  * per-source video AUC (FF++, DFDC, SocialDF) and balanced accuracy / fakes caught / real flagged at the operating threshold
  * the real-Reel false-alarm rate, per Instagram account (SocialDF real: alphamotivation0 and the held-out officialblazequotes)
  * the same under each video aggregation (median / mean / trim / top30), with or without flip-TTA
and applies the adoption rule from §11A against a saved baseline.

Frame scores are cached (datasets/_eval_cache) so re-aggregating or changing the threshold is instant.
GPU: stop the backend first (4 GB VRAM).

    python -I training/eval_face_suite.py --ckpt face_clip_ft_l14.pt --name baseline
    python -I training/eval_face_suite.py --ckpt face_clip_ft_l14.pt --tta --name l14_tta --baseline baseline
"""

import sys
import json
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image
from loguru import logger
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402
from detection.aggregate import aggregate, MODES  # noqa: E402
from training.face_data import collect, cdf_official, ROOT  # noqa: E402

CACHE = ROOT / "_eval_cache"
OUT = ROOT.parent / "research" / "face_eval"
REEL_ACCOUNTS = ("alphamotivation0", "officialblazequotes")
SOURCES = ("ff", "dfdc", "sdf")


def frame_scores(det, paths, tag, tta, bs=48):
    """Per-frame fake probability for every path; cached per (checkpoint, tta)."""
    CACHE.mkdir(exist_ok=True)
    f = CACHE / f"{tag}.npz"
    have = {}
    if f.exists():
        z = np.load(f, allow_pickle=True)
        have = dict(zip(z["paths"].tolist(), z["probs"].tolist()))
    todo = [p for p in paths if p not in have]
    if todo:
        logger.info(f"scoring {len(todo)} frames ({len(have)} cached) -> {f.name}")
        for i in range(0, len(todo), bs):
            batch = todo[i:i + bs]
            imgs = []
            for p in batch:
                with Image.open(p) as im:
                    imgs.append(im.convert("RGB"))
            for p, s in zip(batch, det.predict(imgs, tta=tta)):
                have[p] = s
            if (i // bs) % 40 == 0:
                logger.info(f"  {i + len(batch)}/{len(todo)}")
        np.savez(f, paths=np.array(list(have)), probs=np.array(list(have.values())))
    return np.array([have[p] for p in paths])


def video_scores(vids, labels, probs, mode):
    g = defaultdict(list)
    for v, y, p in zip(vids, labels, probs):
        g[v].append((y, p))
    keys = list(g)
    return (keys, np.array([g[k][0][0] for k in keys]), np.array([aggregate([q[1] for q in g[k]], mode) for k in keys]))


def op_point(vy, vp, thr):
    fl = vp >= thr
    real, fake = (~fl[vy == 0]), fl[vy == 1]
    return {"real_flagged": float(1 - real.mean()) if real.size else None,
            "fakes_caught": float(fake.mean()) if fake.size else None,
            "bal_acc": float(0.5 * (real.mean() + fake.mean())) if real.size and fake.size else None}


def val_thresholds(det, tta, ref_thr, budget=None):
    """Per-aggregation threshold with the same VAL real-video false-alarm rate as median@ref_thr (mean over FF++ and DFDC),
    so aggregations are compared at an equal false-alarm budget instead of at one fixed number."""
    rows = [r for r in collect(("ff", "dfdc")) if r[4] == "val"]
    probs = frame_scores(det, [r[0] for r in rows], f"{Path(det.ckpt_path).stem}_tta{int(tta)}_val", tta)
    src = np.array([r[3] for r in rows])

    def fpr(mode, t):
        out = []
        for s in ("ff", "dfdc"):
            m = src == s
            _, vy, vp = video_scores([rows[i][2] for i in np.where(m)[0]], [rows[i][1] for i in np.where(m)[0]], probs[m], mode)
            out.append(np.mean(vp[vy == 0] >= t))
        return float(np.mean(out))

    budget = fpr("median", ref_thr) if budget is None else budget
    grid = np.round(np.arange(0.30, 0.995, 0.005), 3)
    thr = {m: float(min((g for g in grid if fpr(m, g) <= budget + 1e-9), default=0.99)) for m in MODES}
    logger.info(f"VAL real false-alarm budget {budget:.1%} (median@{ref_thr:.2f}) -> thresholds {thr}")
    return thr, budget


def evaluate(det, tta, thr):
    """thr: one float for every aggregation, or {aggregation: threshold}."""
    thr = thr if isinstance(thr, dict) else {m: thr for m in MODES}
    rows = [r for r in collect(SOURCES) if r[4] == "test"]
    paths = [r[0] for r in rows]
    tag = f"{Path(det.ckpt_path).stem}_tta{int(tta)}"
    probs = frame_scores(det, paths, tag, tta)
    src = np.array([r[3] for r in rows])
    result = {"ckpt": Path(det.ckpt_path).name, "tta": tta, "aggregations": {}}
    for mode in MODES:
        per = {"thr": thr[mode]}
        for s in SOURCES:
            m = src == s
            keys, vy, vp = video_scores([rows[i][2] for i in np.where(m)[0]], [rows[i][1] for i in np.where(m)[0]], probs[m], mode)
            entry = {"videos": len(vy), "real": int((vy == 0).sum()), "fake": int((vy == 1).sum()), **op_point(vy, vp, thr[mode])}
            entry["auc"] = float(roc_auc_score(vy, vp)) if len(set(vy)) == 2 else None
            if s == "sdf":
                accounts = {}
                for acc in REEL_ACCOUNTS:
                    sel = np.array([k.startswith(acc) for k in keys]) & (vy == 0)
                    accounts[acc] = {"real_videos": int(sel.sum()),
                                     "real_flagged": float((vp[sel] >= thr[mode]).mean()) if sel.any() else None}
                entry["real_reel_accounts"] = accounts
            per[s] = entry
        result["aggregations"][mode] = per
    return result


def official_cdf(det, tta, thr):
    """Celeb-DF v2 official test list, video level: the number papers report. Fair only for models not trained on Celeb-DF."""
    rows = cdf_official()
    if not rows:
        return None
    probs = frame_scores(det, [r[0] for r in rows], f"{Path(det.ckpt_path).stem}_tta{int(tta)}_cdfofficial", tta)
    out = {}
    for mode in MODES:
        t = thr[mode] if isinstance(thr, dict) else thr
        _, vy, vp = video_scores([r[2] for r in rows], [r[1] for r in rows], probs, mode)
        out[mode] = {"videos": len(vy), "real": int((vy == 0).sum()), "fake": int((vy == 1).sum()),
                     "auc": float(roc_auc_score(vy, vp)), "thr": t, **op_point(vy, vp, t)}
    return out


def fmt(x, pct=True):
    return "  -  " if x is None else (f"{x:6.1%}" if pct else f"{x:6.3f}")


def report(r):
    print(f"\n=== {r['ckpt']}  tta={r['tta']}  (TEST, video level) ===")
    print(f"{'aggregation':<8} {'thr':>5} {'FF++ AUC':>9} {'DFDC AUC':>9} {'SDF AUC':>8} | {'FF++ caught':>11} {'DFDC caught':>11} | "
          f"{'FF++ FA':>7} {'DFDC FA':>7} | {'Reel FA (alpha / blaze)':>24}")
    for mode, per in r["aggregations"].items():
        a = per["sdf"]["real_reel_accounts"]
        print(f"{mode:<8} {per['thr']:5.3f} {fmt(per['ff']['auc'], False):>9} {fmt(per['dfdc']['auc'], False):>9} {fmt(per['sdf']['auc'], False):>8} | "
              f"{fmt(per['ff']['fakes_caught']):>11} {fmt(per['dfdc']['fakes_caught']):>11} | "
              f"{fmt(per['ff']['real_flagged']):>7} {fmt(per['dfdc']['real_flagged']):>7} | "
              f"{fmt(a['alphamotivation0']['real_flagged'])} / {fmt(a['officialblazequotes']['real_flagged'])}")
    n = r["aggregations"]["median"]
    print(f"videos: FF++ {n['ff']['real']}r/{n['ff']['fake']}f, DFDC {n['dfdc']['real']}r/{n['dfdc']['fake']}f, "
          f"SocialDF {n['sdf']['real']}r/{n['sdf']['fake']}f  |  reel real videos: "
          + ", ".join(f"{k} {v['real_videos']}" for k, v in n['sdf']['real_reel_accounts'].items()))


def adopt(new, base, mode="median"):
    """§11A rule: AUC up on FF++ AND DFDC, real-Reel false alarms not worse (end-to-end accuracy is checked separately)."""
    n, b = new["aggregations"][mode], base["aggregations"]["median"]
    checks = {
        "FF++ AUC improves": n["ff"]["auc"] > b["ff"]["auc"],
        "DFDC AUC improves": n["dfdc"]["auc"] > b["dfdc"]["auc"],
        "real-Reel false alarms not higher": all(
            (n["sdf"]["real_reel_accounts"][a]["real_flagged"] or 0) <= (b["sdf"]["real_reel_accounts"][a]["real_flagged"] or 0) + 1e-9
            for a in REEL_ACCOUNTS),
    }
    print(f"\nAdoption rule vs baseline (aggregation '{mode}'):")
    for k, v in checks.items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")
    print("  [todo] end-to-end /analyze/video accuracy on the 41 FF++ videos must also improve (run separately)")
    print("  => " + ("candidate passes the automatic checks" if all(checks.values()) else "do NOT adopt"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default=settings.FACE_CLIP_CKPT, help="file name under backend/models")
    ap.add_argument("--thr", type=float, default=None, help="operating threshold on the raw probability (default: settings.FACE_CLIP_THR)")
    ap.add_argument("--tta", action="store_true", help="average each face with its horizontal flip")
    ap.add_argument("--match-val-fpr", action="store_true",
                    help="give each aggregation the threshold with the same VAL false-alarm rate as median at --thr")
    ap.add_argument("--fpr-budget", type=float, default=None,
                    help="with --match-val-fpr: use this VAL false-alarm rate (e.g. the baseline's) instead of median@--thr")
    ap.add_argument("--cdf-official", action="store_true",
                    help="also report the Celeb-DF v2 official test list (only fair for models never trained on Celeb-DF)")
    ap.add_argument("--name", default=None, help="save results to research/face_eval/<name>.json")
    ap.add_argument("--baseline", default=None, help="name of a saved result to apply the adoption rule against")
    args = ap.parse_args()

    from detection.face_clip_detector import FaceCLIPDetector
    det = FaceCLIPDetector(str(Path(__file__).resolve().parent.parent / "models" / args.ckpt))
    if not det.is_loaded:
        sys.exit(f"could not load {args.ckpt}")
    thr = args.thr if args.thr is not None else det.thr
    budget = None
    if args.match_val_fpr:
        thr, budget = val_thresholds(det, args.tta, thr, args.fpr_budget)
    res = evaluate(det, args.tta, thr)
    res["val_fpr_budget"] = budget
    if args.cdf_official:
        res["cdf_official"] = official_cdf(det, args.tta, thr)
        if res["cdf_official"]:
            print("\nCeleb-DF v2 official test list (video level):")
            for mode, m in res["cdf_official"].items():
                print(f"  {mode:<7} AUC {m['auc']:.3f} | thr {m['thr']:.3f}: fakes caught {m['fakes_caught']:.1%}, "
                      f"real flagged {m['real_flagged']:.1%}, balanced acc {m['bal_acc']:.1%}  ({m['real']} real / {m['fake']} fake)")
    report(res)
    if args.name:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{args.name}.json").write_text(json.dumps(res, indent=2))
        print(f"\nsaved research/face_eval/{args.name}.json")
    if args.baseline:
        adopt(res, json.loads((OUT / f"{args.baseline}.json").read_text()))


if __name__ == "__main__":
    main()
