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
FAKE_OUT = ROOT / "datasets" / "own_crops" / "fake"
REAL_OUT = ROOT / "datasets" / "own_crops" / "real"


def main():
    fd = get_face_detector()
    target_crops = 25

    # ─────────────────────────────────────────────────────────────
    # 1. ADITYA: Top is Deepfake, Bottom is Real
    # ─────────────────────────────────────────────────────────────
    v1 = DF_DIR / "ADITYA_DTZ-_5bkzMK.mp4"
    if v1.exists():
        cap = cv2.VideoCapture(str(v1))
        tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        stride = max(1, tot // target_crops)
        saved_f, saved_r = 0, 0
        for fi in range(0, tot, stride):
            if saved_f >= target_crops and saved_r >= target_crops:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
            ret, bgr = cap.read()
            if not ret: continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            _, boxes, _, _ = fd.detect(Image.fromarray(rgb), max_faces=4)
            if boxes is not None:
                for b in boxes:
                    cy = (b[1] + b[3]) / 2
                    x1, y1, x2, y2 = [int(round(float(c))) for c in b]
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(rgb.shape[1], x2), min(rgb.shape[0], y2)
                    if x2 - x1 < 30 or y2 - y1 < 30: continue
                    crop = cv2.resize(bgr[y1:y2, x1:x2], (224, 224), interpolation=cv2.INTER_LINEAR)
                    if cy < h / 2 and saved_f < target_crops:
                        cv2.imwrite(str(FAKE_OUT / f"aditya__aditya-df-top_f{fi:05d}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
                        saved_f += 1
                    elif cy > h / 2 and saved_r < target_crops:
                        cv2.imwrite(str(REAL_OUT / f"aditya__aditya-real-bottom_f{fi:05d}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
                        saved_r += 1
        cap.release()
        logger.info(f"ADITYA: extracted {saved_f} fake (top) + {saved_r} real (bottom) crops")

    # ─────────────────────────────────────────────────────────────
    # 2. Ozair Tareen: Top is Real, Bottom is Deepfake
    # ─────────────────────────────────────────────────────────────
    v2 = DF_DIR / "Ozair Tareen_DdEYWQWC8uF.mp4"
    if v2.exists():
        cap = cv2.VideoCapture(str(v2))
        tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        stride = max(1, tot // target_crops)
        saved_f, saved_r = 0, 0
        for fi in range(0, tot, stride):
            if saved_f >= target_crops and saved_r >= target_crops:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
            ret, bgr = cap.read()
            if not ret: continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            _, boxes, _, _ = fd.detect(Image.fromarray(rgb), max_faces=4)
            if boxes is not None:
                for b in boxes:
                    cy = (b[1] + b[3]) / 2
                    x1, y1, x2, y2 = [int(round(float(c))) for c in b]
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(rgb.shape[1], x2), min(rgb.shape[0], y2)
                    if x2 - x1 < 30 or y2 - y1 < 30: continue
                    crop = cv2.resize(bgr[y1:y2, x1:x2], (224, 224), interpolation=cv2.INTER_LINEAR)
                    if cy > h / 2 and saved_f < target_crops:
                        cv2.imwrite(str(FAKE_OUT / f"ozair-tareen__ozair-df-bottom_f{fi:05d}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
                        saved_f += 1
                    elif cy < h / 2 and saved_r < target_crops:
                        cv2.imwrite(str(REAL_OUT / f"ozair-tareen__ozair-real-top_f{fi:05d}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
                        saved_r += 1
        cap.release()
        logger.info(f"Ozair Tareen: extracted {saved_f} fake (bottom) + {saved_r} real (top) crops")

    # ─────────────────────────────────────────────────────────────
    # 3. Akash Lamba: Full screen face is Deepfake (ignore corner)
    # ─────────────────────────────────────────────────────────────
    v3 = DF_DIR / "Akash Lamba_DXwSPgJS6On.mp4"
    if v3.exists():
        cap = cv2.VideoCapture(str(v3))
        tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        stride = max(1, tot // target_crops)
        saved_f = 0
        for fi in range(0, tot, stride):
            if saved_f >= target_crops: break
            cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
            ret, bgr = cap.read()
            if not ret: continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            _, boxes, _, _ = fd.detect(Image.fromarray(rgb), max_faces=4)
            if boxes is not None:
                # Pick largest face (main deepfake face > 200px)
                boxes_sorted = sorted(boxes, key=lambda b: (b[2]-b[0])*(b[3]-b[1]), reverse=True)
                b = boxes_sorted[0]
                if (b[3] - b[1]) >= 150:
                    x1, y1, x2, y2 = [int(round(float(c))) for c in b]
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(rgb.shape[1], x2), min(rgb.shape[0], y2)
                    crop = cv2.resize(bgr[y1:y2, x1:x2], (224, 224), interpolation=cv2.INTER_LINEAR)
                    cv2.imwrite(str(FAKE_OUT / f"akash-lamba__akash-lamba-df_f{fi:05d}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    saved_f += 1
        cap.release()
        logger.info(f"Akash Lamba: extracted {saved_f} fake (full-screen) crops")

    # ─────────────────────────────────────────────────────────────
    # 4 & 5. Lily Ai (Ddso2p9N4mK) & luccaa.ai: Standard Deepfake Reels
    # ─────────────────────────────────────────────────────────────
    for std_name, tag in [("Lily Ai_Ddso2p9N4mK.mp4", "lily-ai-split"), ("luccaa.ai_DfA_zIyxJ8u.mp4", "luccaa-ai")]:
        vp = DF_DIR / std_name
        if not vp.exists(): continue
        cap = cv2.VideoCapture(str(vp))
        tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        stride = max(1, tot // target_crops)
        saved = 0
        for fi in range(0, tot, stride):
            if saved >= target_crops: break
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
                    cv2.imwrite(str(FAKE_OUT / f"{tag}__{tag}_f{fi:05d}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    saved += 1
        cap.release()
        logger.info(f"{std_name}: extracted {saved} fake crops")

    logger.info("Custom split labeling ingestion COMPLETE!")


if __name__ == "__main__":
    main()
