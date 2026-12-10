# Raw face-model (CLIP L/14 fine-tune) outputs on REAL faces from unseen domains vs fakes, per video (median of crops).
# Answers: why do real phone/Reel videos show 65-85%, and where should the face threshold be for real-world content?
import sys, glob, os, random, re
sys.path.insert(0, "D:/Capstone Project/backend")
import torch
torch.cuda.is_available = lambda: False
torch.set_num_threads(8)
import numpy as np
from PIL import Image
from detection.face_clip_detector import FaceCLIPDetector

D = "D:/Capstone Project/datasets"
rnd = random.Random(0)
det = FaceCLIPDetector()
print("model thr", det.thr, flush=True)


def vid(path):
    b = os.path.basename(path)
    return re.sub(r"_f\d+\.jpg$", "", b)


def sample(pattern, n_videos, per_video=4):
    by = {}
    for p in glob.glob(pattern):
        by.setdefault(vid(p), []).append(p)
    keys = sorted(by); rnd.shuffle(keys)
    out = {}
    for k in keys[:n_videos]:
        ps = sorted(by[k]); rnd.shuffle(ps)
        out[k] = ps[:per_video]
    return out


groups = {
    "sdf_real_alphamotivation0": sample(D + "/sdf_crops/real/alphamotivation0__*.jpg", 60),
    "sdf_real_officialblazequotes": sample(D + "/sdf_crops/real/officialblazequotes__*.jpg", 60),
    "ff_test_real": sample(D + "/face_ff/test/real/*.jpg", 60),
    "ff_test_fake": sample(D + "/face_ff/test/fake/*.jpg", 80),
    "sdf_fake": sample(D + "/sdf_crops/fake/*.jpg", 60),
}
res = {}
for g, vids in groups.items():
    meds = []
    for k, ps in vids.items():
        probs = det.predict([Image.open(p).convert("RGB") for p in ps])
        meds.append(float(np.median(probs)))
    res[g] = np.array(meds)
    print(g, "videos", len(meds), flush=True)

np.save("D:/tmp_tf/face_real_dist.npy", res, allow_pickle=True)
scale = lambda p: det.to_cnn_scale(p)
print("\nper-video median RAW prob | shown as (rescaled) | flagged at shown>=0.80 (raw>=thr)")
for g, m in res.items():
    q = np.percentile(m, [10, 50, 90])
    print(f"{g:30s} raw p10/50/90 {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f} | shown median {scale(q[1]):.2f} | "
          f"flagged {np.mean(m >= det.thr)*100:4.1f}% | shown>=0.65 {np.mean([scale(x) >= .65 for x in m])*100:4.1f}%")
real = np.concatenate([res["sdf_real_alphamotivation0"], res["sdf_real_officialblazequotes"], res["ff_test_real"]])
for t in (0.602, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90):
    print(f"raw thr {t:.3f}: real flagged sdf_alpha {np.mean(res['sdf_real_alphamotivation0'] >= t)*100:4.1f}% "
          f"sdf_blaze {np.mean(res['sdf_real_officialblazequotes'] >= t)*100:4.1f}% ff_real {np.mean(res['ff_test_real'] >= t)*100:4.1f}% | "
          f"fakes caught ff {np.mean(res['ff_test_fake'] >= t)*100:4.1f}% sdf {np.mean(res['sdf_fake'] >= t)*100:4.1f}%")
