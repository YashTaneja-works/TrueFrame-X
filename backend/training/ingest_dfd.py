"""
ingest_dfd.py — High-Performance Ingestion of Google/Jigsaw DeepFake Detection (DFD) dataset.

Streams video files directly from archive.zip (zero 25GB unzipping required), detects faces
using GPU MTCNN, enforces strict actor-disjoint splits, and saves 224x224 face crops to:
datasets/face_dfd/{train,val,test}/{real,fake}/
"""

import os
import re
import tempfile
import zipfile
import argparse
from pathlib import Path
from loguru import logger
import cv2
import torch
from facenet_pytorch import MTCNN
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent / "datasets"

TRAIN_ACTORS = {f"{i:02d}" for i in range(1, 21)}   # 01 - 20 (20 actors)
VAL_ACTORS   = {f"{i:02d}" for i in range(21, 25)}  # 21 - 24 (4 actors)
TEST_ACTORS  = {f"{i:02d}" for i in range(25, 29)}  # 25 - 28 (4 actors)

def get_actor_split(vname: str) -> str:
    """Returns train, val, test, or None (if cross-split actor pair)."""
    prefix = vname.split("__")[0]
    actors = set(re.findall(r"\b(\d{2})\b", prefix))
    if not actors:
        return "train"
    
    if actors.issubset(TRAIN_ACTORS):
        return "train"
    if actors.issubset(VAL_ACTORS):
        return "val"
    if actors.issubset(TEST_ACTORS):
        return "test"
    
    return None  # Mixed cross-split pair, skip to ensure zero identity leakage

def setup_dirs(target_dir: Path):
    for split in ("train", "val", "test"):
        for label in ("real", "fake"):
            (target_dir / split / label).mkdir(parents=True, exist_ok=True)

def process_dfd_zip(zip_path: Path, target_dir: Path, max_real_frames: int = 12, max_fake_frames: int = 8):
    setup_dirs(target_dir)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"Initializing MTCNN face detector on {device}...")
    mtcnn = MTCNN(keep_all=False, select_largest=True, post_process=False, device=device)

    logger.info(f"Opening {zip_path}...")
    with zipfile.ZipFile(zip_path, 'r') as zf:
        mp4_names = [n for n in zf.namelist() if n.lower().endswith(".mp4")]
        logger.info(f"Total video files in archive: {len(mp4_names)}")

        stats = {"train_real": 0, "train_fake": 0, "val_real": 0, "val_fake": 0, "test_real": 0, "test_fake": 0, "skipped_split": 0}
        
        for idx, name in enumerate(mp4_names):
            vname = Path(name).stem
            is_fake = "manipulated" in name.lower() or "fake" in name.lower()
            label = "fake" if is_fake else "real"
            
            split = get_actor_split(vname)
            if split is None:
                stats["skipped_split"] += 1
                continue

            max_frames = max_fake_frames if is_fake else max_real_frames
            out_folder = target_dir / split / label

            # Stream video to temp file for OpenCV decoding
            vbytes = zf.read(name)
            tmp_fd, tmp_path = tempfile.mkstemp(suffix=".mp4")
            with os.fdopen(tmp_fd, 'wb') as f:
                f.write(vbytes)

            cap = cv2.VideoCapture(tmp_path)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if total_frames <= 0:
                cap.release()
                os.unlink(tmp_path)
                continue

            step = max(1, total_frames // max_frames)
            saved = 0
            frame_idx = 0

            while cap.isOpened() and saved < max_frames:
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_idx % step == 0:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_img = Image.fromarray(rgb)
                    try:
                        boxes, _ = mtcnn.detect(pil_img)
                        if boxes is not None and len(boxes) > 0:
                            b = boxes[0]
                            margin = 20
                            x1 = max(0, int(b[0]) - margin)
                            y1 = max(0, int(b[1]) - margin)
                            x2 = min(pil_img.width, int(b[2]) + margin)
                            y2 = min(pil_img.height, int(b[3]) + margin)

                            crop = pil_img.crop((x1, y1, x2, y2)).resize((224, 224), Image.Resampling.BILINEAR)
                            out_name = f"dfd_{vname}_f{frame_idx:05d}.jpg"
                            crop.save(out_folder / out_name, "JPEG", quality=90)
                            saved += 1
                            stats[f"{split}_{label}"] += 1
                    except Exception:
                        pass

                frame_idx += 1

            cap.release()
            os.unlink(tmp_path)

            if (idx + 1) % 50 == 0 or (idx + 1) == len(mp4_names):
                logger.info(
                    f"Processed {idx + 1}/{len(mp4_names)} videos | "
                    f"Crops: TR real={stats['train_real']} fake={stats['train_fake']} | "
                    f"VA real={stats['val_real']} fake={stats['val_fake']} | "
                    f"TE real={stats['test_real']} fake={stats['test_fake']} | "
                    f"Skipped cross-pairs={stats['skipped_split']}"
                )

    logger.info(f"DFD Ingestion Complete! Final stats: {stats}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=str, default=str(ROOT / "_incoming" / "dfd" / "archive.zip"))
    parser.add_argument("--target", type=str, default=str(ROOT / "face_dfd"))
    parser.add_argument("--real-frames", type=int, default=12)
    parser.add_argument("--fake-frames", type=int, default=8)
    args = parser.parse_args()

    process_dfd_zip(Path(args.zip), Path(args.target), args.real_frames, args.fake_frames)
