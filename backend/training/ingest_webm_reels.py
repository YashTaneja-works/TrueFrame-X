import sys
import re
from pathlib import Path
import cv2
from PIL import Image
from loguru import logger

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from detection.face_detector import get_face_detector

REAL_DIR = ROOT / "datasets" / "_incoming" / "DF_V_Real2"
REAL_OUT = ROOT / "datasets" / "own_crops" / "real"


def clean(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9-]+", "-", s).strip("-").lower() or "reel"


def main():
    fd = get_face_detector()
    target_crops = 25
    webms = sorted(REAL_DIR.glob("*.webm"))
    logger.info(f"Found {len(webms)} .webm real reels in {REAL_DIR}")

    total_crops = 0
    for n, v in enumerate(webms, 1):
        name = v.stem
        person = name.split("_")[0] if "_" in name else name
        p_clean = clean(person)
        v_clean = clean(name)

        cap = cv2.VideoCapture(str(v))
        tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if tot <= 0:
            logger.warning(f"Could not read frames from {v.name}")
            cap.release()
            continue

        stride = max(1, tot // target_crops)
        saved = 0
        for fi in range(0, tot, stride):
            if saved >= target_crops:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
            ret, bgr = cap.read()
            if not ret: continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            _, boxes, _, _ = fd.detect(Image.fromarray(rgb), max_faces=1)
            if boxes is not None and len(boxes) > 0:
                b = boxes[0]
                x1, y1, x2, y2 = [int(round(float(c))) for c in b]
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(rgb.shape[1], x2), min(rgb.shape[0], y2)
                if x2 - x1 >= 30 and y2 - y1 >= 30:
                    crop = cv2.resize(bgr[y1:y2, x1:x2], (224, 224), interpolation=cv2.INTER_LINEAR)
                    out_path = REAL_OUT / f"{p_clean}__{v_clean}_f{fi:05d}.jpg"
                    cv2.imwrite(str(out_path), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    saved += 1
        cap.release()
        total_crops += saved
        logger.info(f"[{n:02d}/{len(webms)}] {v.name}: extracted {saved} crops (frames: {tot})")

    logger.info(f"DONE: Extracted {total_crops} crops from {len(webms)} .webm real reels into {REAL_OUT}")


if __name__ == "__main__":
    main()
