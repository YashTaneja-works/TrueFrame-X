"""
evaluate_reels.py — Measure the detector on real, labelled short-form video clips.

This replaces the synthetic numbers that reels_eval.py used to print. Nothing here is
simulated: every number comes from running the production pipeline on frames you supply.

Manifest CSV columns:
    video_path   path to an .mp4 (best: a screen recording made WITH the app's own capture path,
                 so MediaProjection scaling, reel re-encoding and UI overlays are in the loop)
    label        0 = authentic, 1 = deepfake
    video_id     optional; clips of the same person/source should share a group id
    source       optional free text, e.g. "ig_real", "yt_shorts_real", "faceswap_app", "celebdf_fake"

Usage (from backend/):
    python evaluation/evaluate_reels.py --manifest clips.csv --out evaluation/out
    python evaluation/evaluate_reels.py --manifest clips.csv --crf 28 35      # re-encode sweep (needs ffmpeg)
    python evaluation/evaluate_reels.py --manifest clips.csv --save-crops crops/   # harvest fine-tune data

What to read in the output:
    * per-score AUC / TPR@5%FPR tells you WHICH branch carries signal on reels and which one only
      adds false positives (compare cnn_score, face_swap_risk, ai_generated_score, confidence ...).
    * thr@5%FPR is the data-driven detection threshold for that score on reels.
    * coverage = share of clips that produced any quality-valid face frame at all.
"""

import sys
import json
import shutil
import argparse
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image
from loguru import logger

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import settings  # noqa: E402
from reels_eval import compute_comprehensive_metrics  # noqa: E402

SCORE_COLUMNS = [
    "confidence",               # what the app currently thresholds (legacy fusion)
    "cnn_score",                # EfficientNet-B4 alone (temperature calibrated)
    "face_swap_risk",           # CNN + FFT + seam rule
    "ai_generated_risk",        # CLIP probe rule
    "ai_generated_score",       # raw CLIP probe
    "frequency_artifact_score", # raw FFT heuristic
    "blending_score",           # raw seam heuristic
    "spatial_artifact_score",   # raw micro-texture heuristic
]


def sample_frames(video_path: str, fps: float, max_frames: int):
    cap = cv2.VideoCapture(video_path)
    native = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, int(round(native / fps)))
    idx, taken = 0, 0
    while taken < max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            yield idx, Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            taken += 1
        idx += 1
    cap.release()


def reencode(src: str, crf: int, tmp_dir: Path) -> str:
    out = str(tmp_dir / f"{Path(src).stem}_crf{crf}.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-c:v", "libx264", "-crf", str(crf),
         "-preset", "veryfast", "-an", out],
        check=True,
    )
    return out


def run_frames(pipeline, df: pd.DataFrame, fps: float, max_frames: int, crf, crop_dir) -> pd.DataFrame:
    rows = []
    tmp = Path(tempfile.mkdtemp(prefix="reels_eval_"))
    try:
        for r in df.itertuples():
            path = reencode(r.video_path, crf, tmp) if crf else r.video_path
            for frame_idx, img in sample_frames(path, fps, max_frames):
                if crop_dir is not None:
                    _, boxes, _, crops = pipeline.face_detector.detect(img)[0:4]
                    if crops:
                        d = Path(crop_dir) / ("fake" if r.label == 1 else "real")
                        d.mkdir(parents=True, exist_ok=True)
                        Image.fromarray(crops[0]).save(d / f"{r.video_id}_f{frame_idx:05d}.jpg", quality=95)
                res = pipeline.analyze_frame(img)  # no session_id: no temporal smoothing, pure per-frame
                rows.append({
                    "video_id": r.video_id, "video_path": r.video_path, "label": r.label, "source": r.source,
                    "frame": frame_idx, "pred_label": res.label, "faces": res.faces_detected,
                    "quality_valid": res.quality_valid, "quality_score": res.quality_score,
                    "quality_reason": res.quality_rejection_reason,
                    **{c: getattr(res, c) for c in SCORE_COLUMNS},
                })
            if crf:
                Path(path).unlink(missing_ok=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pd.DataFrame(rows)


def aggregate_clips(frames: pd.DataFrame) -> pd.DataFrame:
    """One row per clip: median of each score over quality-valid face frames."""
    out = []
    for vid, g in frames.groupby("video_id", sort=False):
        valid = g[(g["faces"] > 0) & (g["quality_valid"])]
        row = {
            "video_id": vid, "label": int(g["label"].iloc[0]), "source": g["source"].iloc[0],
            "n_frames": len(g), "no_face_frac": float((g["faces"] == 0).mean()),
            "valid_frac": len(valid) / max(1, len(g)),
        }
        for c in SCORE_COLUMNS:
            row[c] = float(valid[c].median()) if len(valid) else np.nan
        out.append(row)
    return pd.DataFrame(out)


def score_report(clips: pd.DataFrame) -> pd.DataFrame:
    scored = clips.dropna(subset=["confidence"])
    rows = []
    for c in SCORE_COLUMNS:
        m = compute_comprehensive_metrics(
            scored["label"].values, scored[c].values, threshold=settings.DETECTION_THRESHOLD, n_bootstrap=200
        )
        rows.append({
            "score": c, "AUC": m["ROC_AUC"], "AUC_95CI": f"{m['AUC_CI_95_Low']}-{m['AUC_CI_95_High']}",
            "TPR@1%FPR": m["TPR_at_1%_FPR"], "TPR@5%FPR": m["TPR_at_5%_FPR"], "EER": m["EER"],
            "EER_thr": m["EER_Threshold"], "FPR@cfg_thr": m["Real_FPR"], "TPR@cfg_thr": m["Fake_TPR"],
        })
    return pd.DataFrame(rows).sort_values("AUC", ascending=False)


def main():
    ap = argparse.ArgumentParser(description="Evaluate TrueFrame-X on real labelled clips")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", default="evaluation/out")
    ap.add_argument("--fps", type=float, default=1.0, help="sampled frames per second of video")
    ap.add_argument("--max-frames", type=int, default=40)
    ap.add_argument("--crf", type=int, nargs="*", default=[], help="also evaluate after x264 re-encode at these CRFs")
    ap.add_argument("--save-crops", default=None, help="dump primary-face crops here (real/ fake/) for fine-tuning")
    args = ap.parse_args()

    df = pd.read_csv(args.manifest)
    if "video_id" not in df:
        df["video_id"] = [Path(p).stem for p in df["video_path"]]
    if "source" not in df:
        df["source"] = "unknown"
    if df["label"].nunique() < 2:
        sys.exit("Manifest needs both authentic (0) and deepfake (1) clips.")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    settings.ENABLE_GRADCAM = False  # not needed for scoring; saves ~65 ms/frame
    settings.FUSION_MODE = "legacy"  # compute every component; per-branch columns give the ablation
    from detection.pipeline import get_pipeline
    pipeline = get_pipeline()
    pipeline.model_manager.load()

    summary = {}
    for crf in [None] + list(args.crf):
        tag = "native" if crf is None else f"crf{crf}"
        logger.info(f"=== Evaluating [{tag}] on {len(df)} clips ===")
        frames = run_frames(pipeline, df, args.fps, args.max_frames, crf, args.save_crops if crf is None else None)
        clips = aggregate_clips(frames)
        frames.to_csv(out / f"frames_{tag}.csv", index=False)
        clips.to_csv(out / f"clips_{tag}.csv", index=False)

        report = score_report(clips)
        print(f"\n[{tag}] clips={len(clips)}  coverage={clips['confidence'].notna().mean():.0%}  "
              f"real={int((clips.label == 0).sum())} fake={int((clips.label == 1).sum())}")
        print(report.to_string(index=False))

        thr = settings.DETECTION_THRESHOLD
        by_src = (clips.dropna(subset=["confidence"]).assign(flagged=lambda d: d["confidence"] >= thr)
                  .groupby(["source", "label"]).agg(clips=("flagged", "size"), flagged=("flagged", "mean")))
        print(f"\nShare of clips flagged at confidence >= {thr} (want ~0 for label 0, ~1 for label 1):")
        print(by_src.to_string())
        reasons = frames.loc[~frames["quality_valid"] & (frames["faces"] > 0), "quality_reason"].dropna()
        if len(reasons):
            top = reasons.str.replace(r"[\d.]+", "#", regex=True).value_counts().head(5)
            print("\nTop quality-gate rejection reasons (frames with a face):")
            print(top.to_string())
        summary[tag] = {"scores": report.to_dict("records"), "coverage": float(clips["confidence"].notna().mean())}

    (out / "metrics.json").write_text(json.dumps(summary, indent=2, default=str))
    print(f"\nWrote frames_*.csv, clips_*.csv, metrics.json to {out}")


if __name__ == "__main__":
    main()
