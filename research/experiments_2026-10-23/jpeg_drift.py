# Does JPEG compression / downscaling push the single-image AI score up on REAL content?
# One middle frame per test clip (never trained on), scored as-is and after re-encoding. CPU only.
import sys, io, csv, random
sys.path.insert(0, "D:/Capstone Project/backend")
import torch
torch.cuda.is_available = lambda: False
import cv2
import numpy as np
from PIL import Image
from detection.ai_frame_detector import AIFrameDetector

rnd = random.Random(0)
rows = list(csv.DictReader(open("D:/Capstone Project/datasets/ai_manifest_v2.csv", encoding="utf-8")))
test = [r for r in rows if r["split"] == "test"]
pick = {"kinetics700_real(unseen CONTENT class)": 30, "ff_real": 15, "socialdf_real_officialblazequotes(UNSEEN account)": 15,
        "Sora2": 20, "Veo3_1": 20, "Veo3_1_fast": 20}
clips = []
for src, n in pick.items():
    c = [r for r in test if r["source"] == src]
    rnd.shuffle(c)
    clips += c[:n]


def mid_frame(path):
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, n // 2))
    ok, fr = cap.read()
    cap.release()
    return Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)) if ok else None


def jpeg(img, q, short=None):
    if short:
        w, h = img.size
        s = short / min(w, h)
        if s < 1:
            img = img.resize((round(w * s), round(h * s)), Image.BILINEAR)
    b = io.BytesIO()
    img.save(b, "JPEG", quality=q)
    return Image.open(io.BytesIO(b.getvalue()))


VARIANTS = {"orig": lambda im: im, "q95": lambda im: jpeg(im, 95), "q75": lambda im: jpeg(im, 75),
            "q50": lambda im: jpeg(im, 50), "q30": lambda im: jpeg(im, 30),
            "wa_360_q60": lambda im: jpeg(im, 60, 360), "x2_q50": lambda im: jpeg(jpeg(im, 70), 50)}
det = AIFrameDetector()
res = {"real": {v: [] for v in VARIANTS}, "ai": {v: [] for v in VARIANTS}}
for i, r in enumerate(clips):
    im = mid_frame(r["path"])
    if im is None:
        continue
    k = "ai" if r["label"] == "1" else "real"
    for v, f in VARIANTS.items():
        res[k][v].append(det.predict(f(im)))
    if i % 20 == 0:
        print(i, len(clips), flush=True)
print("single-frame AI score; flagged = score >= 0.80")
for v in VARIANTS:
    rs, ais = np.array(res["real"][v]), np.array(res["ai"][v])
    print(f"{v:11s} real: median {np.median(rs):.3f} flagged {np.mean(rs >= .8)*100:5.1f}% | "
          f"AI: median {np.median(ais):.3f} caught {np.mean(ais >= .8)*100:5.1f}%  (n={len(rs)}/{len(ais)})")
