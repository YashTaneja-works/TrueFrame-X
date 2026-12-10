"""
export_feedback.py — Close the user feedback loop: turn media users marked as wrongly classified into training data.

Reads settings.FEEDBACK_DIR/<real|fake>/<photo|video|frame>/ (filled by POST /api/v1/feedback) and writes
  datasets/feedback_manifest.csv   path,label,group,source,split   (same columns as ai_manifest*.csv; videos only)
  datasets/feedback_photos.csv     path,label                       (photos/frames, for a future photo-aware probe)
Every feedback video goes to split=train with source "user_feedback_<real|fake>"; append the manifest rows to the AI
probe manifest and retrain:
  python training/export_feedback.py
  python training/train_ai_probe.py --manifest ../datasets/<merged manifest>.csv --frames 8 --workers 8
User labels are unverified: review the files before training on them.
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402

VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv", ".avi"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def main():
    root = Path(settings.FEEDBACK_DIR)
    out_dir = Path(__file__).resolve().parent.parent.parent / "datasets"
    videos, photos = [], []
    for cls, label in (("real", 0), ("fake", 1)):
        for p in sorted((root / cls).rglob("*")):
            ext = p.suffix.lower()
            if ext in VIDEO_EXT:
                videos.append([str(p), label, f"user_feedback/{p.stem}", f"user_feedback_{cls}", "train"])
            elif ext in IMAGE_EXT:
                photos.append([str(p), label])
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "feedback_manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "label", "group", "source", "split"])
        w.writerows(videos)
    with open(out_dir / "feedback_photos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "label"])
        w.writerows(photos)
    print(f"feedback videos: {len(videos)} (real {sum(r[1] == 0 for r in videos)}, fake {sum(r[1] == 1 for r in videos)}) "
          f"-> {out_dir / 'feedback_manifest.csv'}")
    print(f"feedback photos/frames: {len(photos)} -> {out_dir / 'feedback_photos.csv'}")


if __name__ == "__main__":
    main()
