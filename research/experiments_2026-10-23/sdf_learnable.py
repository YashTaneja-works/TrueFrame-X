import sys, glob, os, numpy as np, torch, open_clip
from PIL import Image
from collections import defaultdict
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
dev = "cuda"
model, _, pre = open_clip.create_model_and_transforms("ViT-B-16", pretrained="openai"); model = model.eval().to(dev)
files, y = [], []
for n, l in (("real", 0), ("fake", 1)):
    fs = sorted(glob.glob(f"D:/Capstone Project/datasets/sdf_crops/{n}/*.jpg")); files += fs; y += [l] * len(fs)
vid = [os.path.basename(f).rsplit("_f", 1)[0] for f in files]; acct = np.array([v.split("__")[0] for v in vid]); y = np.array(y); vid = np.array(vid)
E = []
with torch.no_grad():
    for i in range(0, len(files), 64):
        x = torch.stack([pre(Image.open(f).convert("RGB")) for f in files[i:i + 64]]).to(dev)
        f = model.encode_image(x); E.append((f / f.norm(dim=-1, keepdim=True)).float().cpu().numpy())
E = np.concatenate(E); print("embedded", E.shape, flush=True)
fake_accts = sorted(set(acct[y == 1])); R_TR, R_TE = "alphamotivation0", "officialblazequotes"
print("Leave-one-FAKE-account-out (train: real alphamotivation0 + other fake accounts; test: real officialblazequotes + held-out fake account)")
def clip_auc(m, p):
    g = defaultdict(list)
    for v, yy, pp in zip(vid[m], y[m], p): g[v].append((yy, pp))
    vy = np.array([t[0][0] for t in g.values()]); vp = np.array([np.median([q[1] for q in t]) for t in g.values()])
    return (roc_auc_score(vy, vp) if len(set(vy)) > 1 else float("nan")), len(vy)
for fa in fake_accts:
    tr = ((acct == R_TR) | ((y == 1) & (acct != fa)))
    te = ((acct == R_TE) | (acct == fa))
    if (acct == fa).sum() < 30: continue
    clf = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(E[tr], y[tr])
    auc, n = clip_auc(te, clf.predict_proba(E[te])[:, 1])
    print(f"  held-out fake account {fa:<26} video-level AUC vs unseen real account = {auc:.3f}  ({n} videos)")
rng = np.random.default_rng(0); uv = np.unique(vid); rng.shuffle(uv); trv = set(uv[: int(.7 * len(uv))])
trm = np.array([v in trv for v in vid]); clf = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(E[trm], y[trm])
auc, n = clip_auc(~trm, clf.predict_proba(E[~trm])[:, 1]); print(f"  (leaky) random video split, same accounts in train and test: AUC = {auc:.3f}  ({n} videos)")
