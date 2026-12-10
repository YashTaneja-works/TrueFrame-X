"""
eval_video_e2e.py — End-to-end face-deepfake check on whole videos, through the real pipeline (MTCNN, quality gate,
face model, fusion), as the app's video scan sees them. HANDOFF §11A requires this before adopting any change.

Sets (all held out from training):
    ff_real / ff_fake   FaceForensics++ c23 TEST identities (ids 860-999)
    reel_<account>      real Instagram Reels from SocialDF (alphamotivation0, officialblazequotes)

Step 1 (GPU, slow, resumable): every sampled frame's faces (box, face score, quality ok) are cached per video in
datasets/_eval_cache/e2e_<ckpt>_tta<0|1>.jsonl.
Step 2 (instant): video rules are replayed offline from the cache — median vs mean aggregation, per-person tracking
on/off — so each variant is compared on exactly the same frames.

    python -I training/eval_video_e2e.py                    # all sets, balanced mode (40 frames max)
    python -I training/eval_video_e2e.py --limit 60         # quick run: at most 60 videos per set
    python -I training/eval_video_e2e.py --report-only      # re-print from the cache
"""

import sys
import json
import random
import argparse
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402
from training.face_data import ROOT  # noqa: E402
from training.fetch_datasets import ff_split  # noqa: E402

SDF = Path("E:/SocialDF")
ACCOUNTS = ("alphamotivation0", "officialblazequotes")
VARIANTS = [  # (name, aggregation, threshold on the face-score scale, tracking)
    ("median@0.80 (live)", "median", 0.80, False),
    ("median@0.80 + tracks", "median", 0.80, True),
    ("mean@0.69", "mean", 0.69, False),
    ("mean@0.69 + tracks", "mean", 0.69, True),
]


def video_sets(limit):
    rng = random.Random(7)
    sets = {}
    for lab in ("real", "fake"):
        vids = sorted(p for p in (ROOT / "ff_c23" / lab).glob("*.mp4") if ff_split(p.stem.split("__")[0]) == "test")
        sets[f"ff_{lab}"] = vids
    acct = {}
    for p in (ROOT / "sdf_crops" / "real").glob("*.jpg"):
        a, rest = p.stem.split("__", 1)
        acct[rest.rsplit("_f", 1)[0]] = a
    for p in sorted((SDF / "real_videos").glob("*v.mp4")):
        code = p.name[len("real_"):].split(".fdash")[0]
        if acct.get(code) in ACCOUNTS:
            sets.setdefault(f"reel_{acct[code]}", []).append(p)
    if limit:
        sets = {k: sorted(rng.sample(v, min(limit, len(v)))) for k, v in sets.items()}
    return sets


def collect(sets, cache, mode="balanced"):
    from detection.pipeline import get_pipeline
    from detection.video_analyzer import MODES, sample_frames
    done = set()
    if cache.exists():
        done = {json.loads(l)["video"] for l in cache.read_text().splitlines() if l.strip()}
    todo = [(s, p) for s, ps in sets.items() for p in ps if str(p) not in done]
    print(f"{len(todo)} videos to analyse ({len(done)} cached)", flush=True)
    if not todo:
        return
    pipe = get_pipeline()
    _, max_frames = MODES[mode]
    with cache.open("a") as out:
        for k, (s, p) in enumerate(todo, 1):
            frames = []
            for idx, img in sample_frames(str(p), max_frames):
                r = pipe.analyze_frame(img, face_enabled=True, ai_enabled=False, explain=False)
                frames.append({"i": idx, "n": r.faces_detected, "ok": r.quality_valid, "risk": r.face_swap_risk,
                               "faces": [[b, s_, q] for b, s_, q in zip(r.face_boxes, r.face_swap_risks, r.face_quality_ok)]})
            out.write(json.dumps({"set": s, "video": str(p), "frames": frames}) + "\n")
            out.flush()
            if k % 10 == 0:
                print(f"  {k}/{len(todo)}", flush=True)


def verdict(frames, agg, thr, tracking):
    from detection.video_analyzer import _evidence, track_evidence
    scores = [f["risk"] for f in frames if f["n"] > 0 and f["ok"]]
    ev = _evidence(scores, thr, True, agg=agg)
    if tracking:
        ev = track_evidence([(j, [tuple(x) for x in f["faces"]]) for j, f in enumerate(frames)], thr, agg) or ev
    if ev.valid_frames < settings.MIN_VALID_FRAMES:
        return "INSUFFICIENT"
    return "FAKE" if ev.flagged else "REAL"


def report(cache):
    rows = [json.loads(l) for l in cache.read_text().splitlines() if l.strip()]
    by_set = defaultdict(list)
    for r in rows:
        by_set[r["set"]].append(r["frames"])
    sizes = ", ".join(f"{k} {len(v)}" for k, v in sorted(by_set.items()))
    print(f"\nEnd-to-end face verdicts (AI detector off), videos: {sizes}")
    print(f"{'variant':<22} | {'FF++ fakes caught':>17} {'FF++ real flagged':>17} {'FF++ acc':>8} {'unsure':>7} | "
          + " | ".join(f"{'Reel FA ' + a[:5]:>13}" for a in ACCOUNTS))
    out = {}
    for name, agg, thr, tracking in VARIANTS:
        c = {s: Counter(verdict(f, agg, thr, tracking) for f in vs) for s, vs in by_set.items()}
        fr, ff = c.get("ff_real", Counter()), c.get("ff_fake", Counter())
        n_ff = sum(fr.values()) + sum(ff.values())
        caught = ff["FAKE"] / max(1, sum(ff.values()))
        real_fa = fr["FAKE"] / max(1, sum(fr.values()))
        acc = (ff["FAKE"] + fr["REAL"]) / max(1, n_ff)
        unsure = (fr["INSUFFICIENT"] + ff["INSUFFICIENT"]) / max(1, n_ff)
        reel = {a: c.get(f"reel_{a}", Counter()) for a in ACCOUNTS}
        reel_fa = {a: v["FAKE"] / max(1, sum(v.values())) for a, v in reel.items()}
        print(f"{name:<22} | {caught:17.1%} {real_fa:17.1%} {acc:8.1%} {unsure:7.1%} | "
              + " | ".join(f"{reel_fa[a]:13.1%}" for a in ACCOUNTS))
        out[name] = {"ff_fakes_caught": caught, "ff_real_flagged": real_fa, "ff_accuracy": acc, "ff_insufficient": unsure,
                     "reel_false_alarms": reel_fa, "counts": {s: dict(v) for s, v in c.items()}}
    print("(accuracy counts 'unsure' videos as wrong; Reel FA = real Reels called FACE_DEEPFAKE)")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="max videos per set (0 = all)")
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--name", default=None, help="save the summary to research/face_eval/<name>.json")
    args = ap.parse_args()
    cache = ROOT / "_eval_cache" / f"e2e_{Path(settings.FACE_CLIP_CKPT).stem}_tta{int(settings.FACE_TTA)}.jsonl"
    cache.parent.mkdir(exist_ok=True)
    if not args.report_only:
        collect(video_sets(args.limit), cache)
    res = report(cache)
    if args.name:
        out = ROOT.parent / "research" / "face_eval" / f"{args.name}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=2))
        print(f"saved {out.relative_to(ROOT.parent)}")


if __name__ == "__main__":
    main()
