"""analysis_curves.py - reel-level curves/histograms for v6, v7, v8 from datasets/_eval_cache/reel_*.npz -> analysis_results.json"""
import sys, json
from pathlib import Path
from collections import defaultdict
import numpy as np
from sklearn.metrics import roc_auc_score
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from training.face_data import collect, ROOT
from training.eval_reel_level import video_table, metrics, SOCIAL

OUT = Path(__file__).with_name("analysis_results.json")
rows = [r for r in collect(("own", "chan", "reels", "kin", "cdf", "ff")) if r[4] in ("val", "test")]
res = {}
for v in ("v6", "v7", "v8"):
    z = np.load(ROOT / "_eval_cache" / f"reel_face_clip_ft_l14_{v}.npz", allow_pickle=True)
    cached = dict(zip(z["paths"], z["scores"]))
    keep = [r for r in rows if r[0] in cached]
    vt = video_table(keep, np.array([cached[r[0]] for r in keep]))
    d = {"n_crops": len(keep)}
    # sweep thr at ratio .6 on SOCIAL test
    sweep = []
    for t in np.round(np.linspace(0.0, 1.0, 201), 3):
        tpr, tnr, bal, nf, nr = metrics(vt, SOCIAL, "test", t, 0.6)
        sweep.append([float(t), tpr, tnr, bal])
    d["sweep"] = sweep; d["n_fake"], d["n_real"] = int(nf), int(nr)
    # video-level AUC with mean frame score
    y, s = [], []
    for (src, sp, _), (lab, fr) in vt.items():
        if src in SOCIAL and sp == "test":
            y.append(lab); s.append(float(fr.mean()))
    d["auc_social_test"] = roc_auc_score(y, s)
    ys = {}
    for src in ("chan", "own", "cdf", "ff", "kin"):
        yy, ss = [], []
        for (sr, sp, _), (lab, fr) in vt.items():
            if sr == src and sp == "test": yy.append(lab); ss.append(float(fr.mean()))
        if len(set(yy)) == 2: ys[src] = roc_auc_score(yy, ss)
    d["auc_by_src"] = ys
    res[v] = d
# v8 details
z = np.load(ROOT / "_eval_cache" / "reel_face_clip_ft_l14_v7.npz", allow_pickle=True)
cached = dict(zip(z["paths"], z["scores"])); keep = [r for r in rows if r[0] in cached]
vt = video_table(keep, np.array([cached[r[0]] for r in keep]))
thr, ratio = 0.42, 0.5
tp = fn = tn = fp = 0
fh = {0: [0]*10, 1: [0]*10}; sh = {0: [0]*10, 1: [0]*10}
for (src, sp, _), (lab, fr) in vt.items():
    if src in SOCIAL and sp == "test":
        frac = float((fr >= thr).mean()); pred = frac >= ratio
        if lab: tp += pred; fn += not pred
        else: fp += pred; tn += not pred
        fh[lab][min(int(frac * 10), 9)] += 1
        for x in fr: sh[lab][min(int(x * 10), 9)] += 1
res["final_confusion"] = dict(tp=tp, fn=fn, fp=fp, tn=tn)
res["final_flagfrac_hist"] = {"real": fh[0], "fake": fh[1]}
res["final_framescore_hist"] = {"real": sh[0], "fake": sh[1]}
# per-source rows for v6/v7/v8 at their deployed operating points
ops = {"v6": (0.22, 0.6), "v7": (0.42, 0.5), "v8": (0.44, 0.6)}
per = {}
for v, (t, r) in ops.items():
    z = np.load(ROOT / "_eval_cache" / f"reel_face_clip_ft_l14_{v}.npz", allow_pickle=True)
    cached = dict(zip(z["paths"], z["scores"])); keep = [q for q in rows if q[0] in cached]
    vt2 = video_table(keep, np.array([cached[q[0]] for q in keep]))
    per[v] = {}
    for s in ("chan", "cdf", "ff", "own", "SOCIAL"):
        ss = SOCIAL if s == "SOCIAL" else [s]
        tpr, tnr, bal, nf, nr = metrics(vt2, ss, "test", t, r)
        per[v][s] = [tpr, tnr, bal, nf, nr]
res["ops"] = per
OUT.write_text(json.dumps(res, indent=1))
c = res["final_confusion"]; print(c)
for v in per: print(v, {k: [round(x, 3) for x in a[:3]] + a[3:] for k, a in per[v].items()})
for v in ("v6", "v7", "v8"): print(v, "AUC social test", round(res[v]["auc_social_test"], 3), {k: round(a, 3) for k, a in res[v]["auc_by_src"].items()})
print(res["final_flagfrac_hist"])
