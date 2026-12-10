"""
extract_face_crops.py — Turn labelled face videos into 224x224 face crops with the PRODUCTION crop function.

Reads datasets/face_clips.csv (video_path,label,video_id,source,split) and writes
    datasets/face_crops/{real,fake}/<video_id>_fNNNNN.jpg        for split train + val  (finetune_reels.py splits these by video)
    datasets/face_crops_test/{real,fake}/<video_id>_fNNNNN.jpg   for split test         (never used for training)

    python training/extract_face_crops.py --frames 12
"""

import sys
import csv
import argparse
from pathlib import Path

import cv2
from PIL import Image
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from detection.face_detector import get_face_detector  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent / "datasets"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(ROOT / "face_clips.csv"))
    ap.add_argument("--frames", type=int, default=12)
    ap.add_argument("--out", default=None, help="write ALL crops to <out>/{real,fake}/ regardless of split")
    ap.add_argument("--by-split", action="store_true", help="write crops to <out>/<split>/{real,fake}/ using the csv split column")
    args = ap.parse_args()

    fd = get_face_detector()
    rows = list(csv.DictReader(open(args.csv, newline="")))
    kept = skipped = 0
    for n, r in enumerate(rows):
        if args.by_split:
            base = Path(args.out) / r["split"]
        else:
            base = Path(args.out) if args.out else ROOT / ("face_crops_test" if r["split"] == "test" else "face_crops")
        out = base / ("fake" if r["label"] == "1" else "real")
        out.mkdir(parents=True, exist_ok=True)
        cap = cv2.VideoCapture(r["video_path"])
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total <= 0:
            skipped += 1
            continue
        got = 0
        for k, idx in enumerate(range(0, total, max(1, total // args.frames))):
            if k >= args.frames:
                break
            dst = out / f"{r['video_id']}_f{idx:05d}.jpg"
            if dst.exists():
                got += 1
                continue
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, bgr = cap.read()
            if not ok:
                continue
            _, boxes, probs, crops = fd.detect(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)), max_faces=1)
            if crops:
                cv2.imwrite(str(dst), cv2.cvtColor(crops[0], cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
                got += 1
        cap.release()
        kept += got
        if n % 50 == 0:
            logger.info(f"{n}/{len(rows)} videos, {kept} crops so far")
    logger.info(f"done: {kept} crops, {skipped} unreadable videos")


if __name__ == "__main__":
    main()
