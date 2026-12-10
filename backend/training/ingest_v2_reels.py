import sys
import re
from pathlib import Path
import cv2
from PIL import Image
from loguru import logger

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from detection.face_detector import get_face_detector

DF_DIR = ROOT / "datasets" / "_incoming" / "DF_V2"
REAL_DIR = ROOT / "datasets" / "_incoming" / "DF_V_Real2"

FAKE_OUT = ROOT / "datasets" / "own_crops" / "fake"
REAL_OUT = ROOT / "datasets" / "own_crops" / "real"

# Split-screen comparison videos to exclude from deepfake set to prevent data contamination
EXCLUDE_SPLIT_SCREEN = {
    "ADITYA_DTZ-_5bkzMK.mp4",
    "Akash Lamba_DXwSPgJS6On.mp4",
    "Lily Ai_Ddso2p9N4mK.mp4",
    "luccaa.ai_DfA_zIyxJ8u.mp4",
    "Ozair Tareen_DdEYWQWC8uF.mp4",
    "Pawan Kumar | Tech & AI Tools_DULPVWQEqKv.mp4",
}


def clean(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9-]+", "-", s).strip("-").lower() or "reel"


def process_folder(in_dir: Path, out_dir: Path, is_fake: bool, fd):
    out_dir.mkdir(parents=True, exist_ok=True)
    # Clear existing crops
    for f in out_dir.glob("*.jpg"):
        f.unlink()

    videos = sorted(in_dir.glob("*.mp4"))
    logger.info(f"Processing {'FAKE' if is_fake else 'REAL'} from {in_dir} ({len(videos)} videos)")
    total_crops = 0

    for n, v in enumerate(videos, 1):
        if is_fake and v.name in EXCLUDE_SPLIT_SCREEN:
            logger.info(f"[{n:02d}/{len(videos)}] SKIPPING split-screen comparison video: {v.name}")
            continue

        name = v.stem
        person = name.split("_")[0] if "_" in name else name
        p_clean = clean(person)
        v_clean = clean(name)

        cap = cv2.VideoCapture(str(v))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames <= 0:
            logger.warning(f"Could not read frames from {v.name}")
            cap.release()
            continue

        target_crops = 25
        stride = max(1, total_frames // target_crops)
        vid_crops = 0

        for frame_idx in range(0, total_frames, stride):
            if vid_crops >= target_crops:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, bgr = cap.read()
            if not ret:
                continue

            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb)
            faces_tensor, boxes, probs, crops = fd.detect(img, max_faces=1)
            if crops:
                crop = crops[0]
                out_name = f"{p_clean}__{v_clean}_f{frame_idx:05d}.jpg"
                out_path = out_dir / out_name
                if isinstance(crop, Image.Image):
                    crop.save(out_path, quality=95)
                else:
                    cv2.imwrite(str(out_path), cv2.cvtColor(crop, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
                vid_crops += 1

        cap.release()
        total_crops += vid_crops
        logger.info(f"[{n:02d}/{len(videos)}] {v.name}: extracted {vid_crops} face crops (frames: {total_frames})")

    logger.info(f"DONE {'FAKE' if is_fake else 'REAL'}: {total_crops} face crops saved to {out_dir}")
    return total_crops


def main():
    fd = get_face_detector()
    fake_count = process_folder(DF_DIR, FAKE_OUT, is_fake=True, fd=fd)
    real_count = process_folder(REAL_DIR, REAL_OUT, is_fake=False, fd=fd)
    logger.info(f"=== INGESTION COMPLETE: {fake_count} fake crops, {real_count} real crops ===")


if __name__ == "__main__":
    main()
