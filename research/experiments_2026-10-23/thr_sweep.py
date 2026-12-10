import csv, hashlib, numpy as np, joblib
from pathlib import Path
from collections import defaultdict
cache = Path("D:/Capstone Project/datasets/_feat_cache")
probe = joblib.load("D:/Capstone Project/backend/models/ai_frame_probe_v1.joblib")["model"]
by = defaultdict(list)
for r in csv.DictReader(open("D:/Capstone Project/datasets/ai_manifest.csv")):
    if r["split"] != "test": continue
    key = f"{r['path']}|test|8|480|ViT-B-16|openai"
    p = cache / (hashlib.md5(key.encode()).hexdigest() + ".npz")
    if not p.exists(): continue
    z = np.load(p); m = z["tags"] == "deg"
    if m.any(): by[(r["source"], r["label"])].append(float(np.median(probe.predict_proba(z["X"][m].astype(np.float32))[:, 1])))
print("thr   " + "  ".join(f"{k[0][:22]:>22}" for k in sorted(by)))
for t in (0.5, 0.61, 0.7, 0.8, 0.9, 0.95):
    print(f"{t:<5} " + "  ".join(f"{np.mean(np.array(v) >= t):>21.1%} " for k, v in sorted(by.items())))
print("(label 1 = AI: higher is better; label 0 = real: lower is better)", {k[0][:22]: k[1] for k in sorted(by)})
