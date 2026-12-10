"""
ingest_celebdf.py — Celeb-DF v2 -> face crops with the production face detector (face_data source "cdf").

Input  datasets/_incoming/celeb-df-v2/{Celeb-real,Celeb-synthesis,YouTube-real}/*.mp4 + List_of_testing_videos.txt
Output datasets/cdf_crops/{real,fake}/cdf_<stem>_fNNNNN.jpg
       datasets/cdf_manifest.csv  (video_id, label, identities, official_test, split)

Two uses, kept apart on purpose:
  * official_test — the 518-video list papers report on. It shares 56 of the 59 celebrities with the rest of the data,
    so it is a fair benchmark ONLY for models never trained on Celeb-DF (eval_face_suite.py --cdf-official).
  * split — identity-disjoint by celebrity (hash of the id): a video goes to test if any celebrity in it is a test
    celebrity, else val, else train. YouTube-real clips have no identity label and are split by clip.
Labels: in List_of_testing_videos.txt 1 = REAL, 0 = FAKE (the opposite of this project's convention); converted here.
Fakes are capped per target celebrity (--max-fake-per-id) so the 5,639 fakes do not swamp the 890 reals.

    python -I training/ingest_celebdf.py --frames 10
"""

import csv
import sys
import random
import hashlib
import argparse
from collections import defaultdict
from pathlib import Path

from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from detection.face_detector import get_face_detector  # noqa: E402
from training.face_data import ROOT  # noqa: E402
from training.ingest_own_videos import extract  # noqa: E402

SRC = ROOT / "_incoming" / "celeb-df-v2"
DST = ROOT / "cdf_crops"
MANIFEST = ROOT / "cdf_manifest.csv"


def celeb_split(key: str) -> str:
    b = int(hashlib.md5(key.encode()).hexdigest(), 16) % 100
    return "test" if b < 15 else "val" if b < 25 else "train"


def videos():
    official = {}
    for line in (SRC / "List_of_testing_videos.txt").read_text().split("\n"):
        if line.strip():
            lab, rel = line.split()
            official[rel] = 0 if lab == "1" else 1
    out = []
    for folder, label in (("Celeb-real", 0), ("YouTube-real", 0), ("Celeb-synthesis", 1)):
        for p in sorted((SRC / folder).glob("*.mp4")):
            parts = p.stem.split("_")
            ids = [x for x in parts if x.startswith("id")] or [f"yt{p.stem}"]
            splits = {celeb_split(i) for i in ids}
            split = "test" if "test" in splits else "val" if "val" in splits else "train"
            out.append({"path": p, "video_id": f"cdf_{p.stem}" if folder != "YouTube-real" else f"cdf_yt{p.stem}",
                        "label": label, "identities": "+".join(ids), "official_test": f"{folder}/{p.name}" in official,
                        "split": split})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=10, help="crops per video")
    ap.add_argument("--max-fake-per-id", type=int, default=40, help="cap on fakes per target celebrity (official test fakes always kept)")
    args = ap.parse_args()

    rows = videos()
    rng = random.Random(0)
    by_target = defaultdict(list)
    for r in rows:
        if r["label"] == 1 and not r["official_test"]:
            by_target[r["identities"].split("+")[0]].append(r)
    dropped = set()
    for lst in by_target.values():
        rng.shuffle(lst)
        dropped.update(id(r) for r in lst[args.max_fake_per_id:])
    rows = [r for r in rows if id(r) not in dropped]
    # official test videos first, so the benchmark is ready early
    rows.sort(key=lambda r: not r["official_test"])

    with MANIFEST.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["video_id", "label", "identities", "official_test", "split"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in w.fieldnames})
    n = defaultdict(int)
    for r in rows:
        n[(r["split"], r["label"])] += 1
    logger.info(f"{len(rows)} videos ({sum(r['official_test'] for r in rows)} official test); per (split,label): {dict(n)}")

    fd = get_face_detector()
    crops = 0
    for k, r in enumerate(rows, 1):
        out = DST / ("fake" if r["label"] else "real")
        out.mkdir(parents=True, exist_ok=True)
        if not any(out.glob(f"{r['video_id']}_f*.jpg")):
            crops += extract(fd, r["path"], out, r["video_id"], args.frames)
        if k % 100 == 0:
            logger.info(f"{k}/{len(rows)} videos, {crops} new crops")
    logger.info(f"done: {crops} new crops -> {DST}")


if __name__ == "__main__":
    main()
