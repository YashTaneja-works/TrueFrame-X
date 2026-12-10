import sys
import re
from pathlib import Path
import cv2
from PIL import Image
from loguru import logger

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from detection.face_detector import get_face_detector

IN_DIR = ROOT / "datasets" / "_incoming" / "DF_V_Real"
OUT_DIR = ROOT / "datasets" / "own_crops" / "real"


def clean(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9-]+", "-", s).strip("-").lower() or "reel"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Remove old non-reel crops
    old_files = list(OUT_DIR.glob("*.jpg"))
    for f in old_files:
        f.unlink()
    logger.info(f"Cleared {len(old_files)} old crops from {OUT_DIR}")

    videos = sorted(IN_DIR.glob("*.mp4"))
    logger.info(f"Found {len(videos)} real reels in {IN_DIR}")
    fd = get_face_detector()

    total_crops = 0
    per_vid = {}

    for n, v in enumerate(videos, 1):
        name = v.stem
        # Extract channel/creator name before the first underscore if present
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
            # Detect primary face
            faces_tensor, boxes, probs, crops = fd.detect(img, max_faces=1)
            if crops:
                crop = crops[0]  # PIL Image or ndarray
                out_name = f"{p_clean}__{v_clean}_f{frame_idx:05d}.jpg"
                out_path = OUT_DIR / out_name
                if isinstance(crop, Image.Image):
                    crop.save(out_path, quality=95)
                else:
                    cv2.imwrite(str(out_path), cv2.cvtColor(crop, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
                vid_crops += 1

        cap.release()
        per_vid[v.name] = vid_crops
        total_crops += vid_crops
        logger.info(f"[{n:02d}/{len(videos)}] {v.name}: extracted {vid_crops} face crops (frames: {total_frames})")

    logger.info(f"DONE: Extracted {total_crops} face crops from {len(videos)} real reels into {OUT_DIR}")


if __name__ == "__main__":
    main()
