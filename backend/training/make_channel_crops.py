"""
make_channel_crops.py — Re-create academic face-swap videos as they look after the phone capture path, then crop faces
with the PRODUCTION detector. Output = face_data source "chan".

Why: every academic crop (Celeb-DF, FF++) comes from clean video, every social crop (reels, kin, own-real) comes from
platform-compressed video, so "looks compressed" correlates with REAL. Putting the SAME channel on real and fake academic
videos removes that shortcut, and the crops carry the face scale / resampling statistics the app actually sends.

Channel per video (random, seeded by video id, identical distribution for real and fake):
    1. platform transcode : scale long side to 480-1280, libx264 crf 23-35 (35% get a 2nd re-upload transcode)
    2. screen             : upscale frame to 1080 px wide (bilinear/bicubic), like the phone display
    3. app capture        : JPEG q92 round trip (ScreenCaptureService.kt JPEG_QUALITY)
    4. production face detection + crop (FaceDetector.detect) on that 1080-wide frame

    python -I training/make_channel_crops.py --cdf-fake 1400 --ff-fake 1400 --frames 6 --workers 10
Writes datasets/chan_crops/{real,fake}/<src>__<video>_fNNNNN.jpg and datasets/chan_manifest.csv
(path,label,video_id,src,split). Re-running skips finished videos.
"""

import os
os.environ.setdefault("DEVICE", "cpu")  # detector runs on CPU in workers; the GPU stays free for training/serving

import io
import sys
import csv
import random
import shutil
import hashlib
import argparse
import subprocess
import tempfile
from pathlib import Path
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parent.parent.parent / "datasets"
DST = ROOT / "chan_crops"
FFMPEG = shutil.which("ffmpeg")
_fd = None


def _init():
    global _fd
    import torch
    torch.set_num_threads(1)
    from detection.face_detector import get_face_detector
    _fd = get_face_detector()


def _rng(key):
    return random.Random(int(hashlib.md5(key.encode()).hexdigest()[:12], 16))


def _transcode(src, dst, long_side, crf, seconds):
    vf = f"scale='if(gt(iw,ih),min({long_side},iw),-2)':'if(gt(iw,ih),-2,min({long_side},ih))'"
    cmd = [FFMPEG, "-y", "-v", "error", "-t", str(seconds), "-i", str(src), "-an", "-vf", vf, "-c:v", "libx264",
           "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-threads", "1", str(dst)]
    subprocess.run(cmd, check=True, timeout=120)


def process(job):
    src, label, video_id, tag, split, frames = job
    out = DST / ("fake" if label else "real")
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{tag}__{video_id}"
    if list(out.glob(f"{stem}_f*.jpg")):
        return [(str(p), label, video_id, tag, split) for p in sorted(out.glob(f"{stem}_f*.jpg"))]
    r = _rng(video_id)
    rows = []
    cap = None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        try:
            a = Path(td) / "a.mp4"
            _transcode(src, a, r.choice([480, 640, 854, 1280]), r.randint(23, 35), 10)
            cur = a
            if r.random() < 0.35:   # re-upload: transcode a second time at lower quality
                b = Path(td) / "b.mp4"
                _transcode(a, b, r.choice([480, 640, 720]), r.randint(26, 36), 10)
                cur = b
            cap = cv2.VideoCapture(str(cur))
            n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if n <= 0:
                return []
            interp = r.choice([cv2.INTER_LINEAR, cv2.INTER_CUBIC])
            idxs = np.linspace(int(n * 0.05), max(int(n * 0.05), int(n * 0.95) - 1), frames).astype(int)
            for idx in idxs:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
                ok, bgr = cap.read()
                if not ok:
                    continue
                h, w = bgr.shape[:2]
                if w != 1080:   # the phone shows the video 1080 px wide
                    bgr = cv2.resize(bgr, (1080, max(2, round(h * 1080 / w))), interpolation=interp)
                ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])   # app JPEG
                bgr = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                _, _, _, crops = _fd.detect(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)), max_faces=1)
                if crops:
                    dst = out / f"{stem}_f{int(idx):05d}.jpg"
                    cv2.imwrite(str(dst), cv2.cvtColor(crops[0], cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
                    rows.append((str(dst), label, video_id, tag, split))
        except Exception as e:  # corrupt clip / ffmpeg failure: skip it
            print(f"skip {src}: {e}", flush=True)
        finally:
            if cap is not None:
                cap.release()
    return rows


def cdf_jobs(n_fake, n_real, seed):
    man = list(csv.DictReader((ROOT / "cdf_manifest.csv").open()))
    base = ROOT / "_incoming" / "Celeb-DF-v2"
    real, fake = [], []
    for m in man:
        stem = m["video_id"][4:]
        for d in ("Celeb-real", "YouTube-real", "Celeb-synthesis"):
            p = base / d / f"{stem}.mp4"
            if p.exists():
                (fake if m["label"] == "1" else real).append((p, int(m["label"]), m["video_id"], "cdf", m["split"]))
                break
    random.Random(seed).shuffle(fake); random.Random(seed).shuffle(real)
    return real[:n_real], fake[:n_fake]


def ff_jobs(n_fake, n_real, seed):
    seen = {}
    for split in ("train", "val", "test"):
        for lab, name in ((0, "real"), (1, "fake")):
            for p in (ROOT / "face_ff" / split / name).glob("*.jpg"):
                seen[(lab, p.stem.rsplit("_f", 1)[0])] = split
    real, fake = [], []
    for (lab, vid), split in seen.items():
        p = ROOT / "ff_c23" / ("fake" if lab else "real") / f"{vid}.mp4"
        if p.exists():
            (fake if lab else real).append((p, lab, "ff_" + vid, "ff", split))
    random.Random(seed).shuffle(fake); random.Random(seed).shuffle(real)
    return real[:n_real], fake[:n_fake]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cdf-fake", type=int, default=1400)
    ap.add_argument("--ff-fake", type=int, default=1400)
    ap.add_argument("--cdf-real", type=int, default=600)
    ap.add_argument("--ff-real", type=int, default=500)
    ap.add_argument("--frames", type=int, default=6)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--limit", type=int, default=0, help="debug: only the first N jobs")
    args = ap.parse_args()
    assert FFMPEG, "ffmpeg not on PATH"

    jobs = []
    for real, fake in (cdf_jobs(args.cdf_fake, args.cdf_real, 0), ff_jobs(args.ff_fake, args.ff_real, 0)):
        jobs += real + fake
    random.Random(1).shuffle(jobs)
    if args.limit:
        jobs = jobs[:args.limit]
    jobs = [(str(p), lab, vid, tag, split, args.frames) for p, lab, vid, tag, split in jobs]
    print(f"{len(jobs)} videos", flush=True)

    man_path = ROOT / "chan_manifest.csv"
    rows = []
    with Pool(args.workers, initializer=_init) as pool:
        for i, got in enumerate(pool.imap_unordered(process, jobs, chunksize=4)):
            rows += got
            if i % 100 == 0:
                print(f"{i}/{len(jobs)} videos, {len(rows)} crops", flush=True)
                with man_path.open("w", newline="") as f:
                    w = csv.writer(f); w.writerow(["path", "label", "video_id", "src", "split"]); w.writerows(rows)
    with man_path.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["path", "label", "video_id", "src", "split"]); w.writerows(rows)
    print(f"done: {len(rows)} crops -> {DST}", flush=True)


if __name__ == "__main__":
    main()
