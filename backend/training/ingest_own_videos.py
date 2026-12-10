"""
ingest_own_videos.py — Turn the team's own videos into face crops for training (face_data source "own").

Put videos here (one folder per PERSON, so the split can keep each person in one split only):
    datasets/own_videos/real/<person>/*.mp4|mov|webm     genuine footage
    datasets/own_videos/fake/<person>/*.mp4|mov|webm     face-swaps of that person (consenting team members only)

Writes datasets/own_crops/{real,fake}/<person>__<video>_fNNNNN.jpg with the production face detector/crop, so training
sees exactly what the app sees. Re-running skips videos that already have crops.

    python -I training/ingest_own_videos.py --frames 16

--kinetics: real faces from the Kinetics-700 YouTube clips already on disk (datasets/ai/real/kinetics700), grouped by
YouTube video id -> datasets/kin_crops/real/<ytid>__<clip>_fNNNNN.jpg (face_data source "kin"). Clips without a
usable face (most action classes) produce nothing.
"""

import re
import sys
import argparse
from pathlib import Path

import cv2
from PIL import Image
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from detection.face_detector import get_face_detector  # noqa: E402
from training.face_data import ROOT  # noqa: E402

SRC = ROOT / "own_videos"
DST = ROOT / "own_crops"
EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".3gp"}


def clean(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9-]+", "-", name).strip("-").lower() or "x"


def extract(fd, video: Path, out: Path, vid: str, frames: int) -> int:
    """Up to `frames` largest-face crops spread over the clip; returns how many were written."""
    cap = cv2.VideoCapture(str(video))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    got = 0
    for k in range(frames):
        idx = int(k * max(1, total - 1) / max(1, frames - 1)) if total > 0 else 0
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, bgr = cap.read()
        if not ok:
            continue
        _, _, _, crops = fd.detect(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)), max_faces=1)
        if crops:
            cv2.imwrite(str(out / f"{vid}_f{idx:05d}.jpg"), cv2.cvtColor(crops[0], cv2.COLOR_RGB2BGR),
                        [cv2.IMWRITE_JPEG_QUALITY, 95])
            got += 1
    cap.release()
    return got


def kinetics(fd, frames: int):
    src = ROOT / "ai" / "real" / "kinetics700"
    out = ROOT / "kin_crops" / "real"
    out.mkdir(parents=True, exist_ok=True)
    clips = sorted(src.glob("*.mp4"))
    with_face = crops = 0
    for n, video in enumerate(clips, 1):
        ytid = clean(video.stem.split("__", 1)[1].rsplit("_", 2)[0]) if "__" in video.stem else clean(video.stem)
        vid = f"{ytid}__{clean(video.stem)}"
        if any(out.glob(f"{vid}_f*.jpg")):
            continue
        got = extract(fd, video, out, vid, frames)
        # keep only clips where a face is present in most sampled frames (a person on screen, not a passer-by)
        if 0 < got < frames // 2:
            for f in out.glob(f"{vid}_f*.jpg"):
                f.unlink()
            got = 0
        with_face += got > 0
        crops += got
        if n % 100 == 0:
            logger.info(f"{n}/{len(clips)} clips, {with_face} with a face, {crops} crops")
    logger.info(f"kinetics done: {with_face} clips with faces, {crops} crops -> {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=16, help="crops per video, spread evenly over the clip")
    ap.add_argument("--kinetics", action="store_true", help="extract real faces from datasets/ai/real/kinetics700")
    args = ap.parse_args()

    fd = get_face_detector()
    if args.kinetics:
        return kinetics(fd, args.frames)
    summary = {}
    for label in ("real", "fake"):
        for person_dir in sorted(p for p in (SRC / label).glob("*") if p.is_dir()):
            person = clean(person_dir.name)
            out = DST / label
            out.mkdir(parents=True, exist_ok=True)
            for video in sorted(v for v in person_dir.rglob("*") if v.suffix.lower() in EXTS):
                vid = f"{person}__{clean(video.stem)}"
                if any(out.glob(f"{vid}_f*.jpg")):
                    continue
                got = extract(fd, video, out, vid, args.frames)
                summary.setdefault((label, person), [0, 0])
                summary[(label, person)][0] += 1
                summary[(label, person)][1] += got
                if got == 0:
                    logger.warning(f"no face found in {video}")
    for (label, person), (videos, crops) in sorted(summary.items()):
        logger.info(f"{label:<4} {person:<20} {videos} new videos, {crops} crops")
    if not summary:
        logger.info(f"nothing new under {SRC}")


if __name__ == "__main__":
    main()
