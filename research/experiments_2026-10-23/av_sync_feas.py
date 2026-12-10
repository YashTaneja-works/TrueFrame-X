# Feasibility study for an audio/lip-sync check (remaining.md item 2, step 1). Read-only on the data.
# Per clip: mouth opening per frame (MediaPipe FaceLandmarker, lip gap / inter-ocular distance),
# speech-band loudness envelope at the video frame rate, then
#   corr0       Pearson(mouth, loudness) at zero lag
#   corr_max    best Pearson over lags -0.4..+0.4 s, lag_s = that lag (+ = mouth after audio)
#   cycles_ps   mouth open/close cycles per second (speech is roughly 4-6/s)
#   vel         mean |d mouth / dt| (mouth speed)
#   face_frac   fraction of frames with a face
# Usage: python av_sync_feas.py OUT.csv   (writes one row per clip, prints AUCs)
import sys, os, glob, csv, random, subprocess
import numpy as np, cv2
from multiprocessing import Pool

MAX_S = 15.0
SHORT = 480
TASK = "D:/tmp_tf/mp/face_landmarker.task"
FF = None


def ffmpeg_bin():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def load_audio(path, sr=16000):
    cmd = [ffmpeg_bin(), "-v", "error", "-t", str(MAX_S), "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0, sr


def envelope(a, sr, fps, n):
    from scipy.signal import butter, sosfiltfilt
    if len(a) < sr // 2:
        return None
    sos = butter(4, [300, 3000], btype="band", fs=sr, output="sos")
    b = sosfiltfilt(sos, a)
    hop = sr / fps
    env = np.array([np.sqrt(np.mean(b[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-12) for i in range(n)])
    return np.log(env + 1e-6)


def mouth_series(path):
    from mediapipe.tasks.python import vision, BaseOptions
    import mediapipe as mp
    opts = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=TASK),
                                        running_mode=vision.RunningMode.VIDEO, num_faces=1)
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    out = []
    with vision.FaceLandmarker.create_from_options(opts) as lm:
        i = 0
        while i < MAX_S * fps:
            ok, fr = cap.read()
            if not ok:
                break
            h, w = fr.shape[:2]
            s = SHORT / min(h, w)
            if s < 1:
                fr = cv2.resize(fr, (int(w * s), int(h * s)))
            img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
            r = lm.detect_for_video(img, int(i * 1000 / fps))
            if r.face_landmarks:
                p = r.face_landmarks[0]
                gap = np.hypot(p[13].x - p[14].x, p[13].y - p[14].y)
                eye = np.hypot(p[33].x - p[263].x, p[33].y - p[263].y)
                out.append(gap / eye if eye > 0 else np.nan)
            else:
                out.append(np.nan)
            i += 1
    cap.release()
    return np.array(out), fps


def pearson(x, y):
    m = ~(np.isnan(x) | np.isnan(y))
    if m.sum() < 30:
        return np.nan
    x, y = x[m], y[m]
    if x.std() < 1e-6 or y.std() < 1e-6:
        return np.nan
    return float(np.corrcoef(x, y)[0, 1])


def features(job):
    group, vpath, apath = job
    try:
        from scipy.signal import find_peaks
        mo, fps = mouth_series(vpath)
        n = len(mo)
        row = dict(group=group, clip=os.path.basename(vpath), n=n, fps=round(fps, 2))
        row["face_frac"] = float(np.mean(~np.isnan(mo))) if n else 0.0
        a, sr = load_audio(apath)
        env = envelope(a, sr, fps, n) if n else None
        if env is None or row["face_frac"] < 0.3:
            return row
        # interpolate short face gaps for the rhythm features only
        idx = np.arange(n); ok = ~np.isnan(mo)
        mi = np.interp(idx, idx[ok], mo[ok])
        k = max(1, int(round(fps / 15)))
        ms = np.convolve(mi, np.ones(k) / k, mode="same")
        row["corr0"] = pearson(mo, env)
        best, lag = -2, 0
        L = int(round(0.4 * fps))
        for d in range(-L, L + 1):
            if d >= 0:
                c = pearson(mo[d:], env[:n - d])
            else:
                c = pearson(mo[:n + d], env[-d:])
            if not np.isnan(c) and c > best:
                best, lag = c, d
        row["corr_max"] = best if best > -2 else np.nan
        row["lag_s"] = lag / fps
        pk, _ = find_peaks(ms, prominence=0.02, distance=max(1, int(fps / 10)))
        row["cycles_ps"] = len(pk) / (n / fps)
        row["vel"] = float(np.mean(np.abs(np.diff(ms))) * fps)
        row["speech_frac"] = float(np.mean(env > np.percentile(env, 20) + 1.0))
        return row
    except Exception as e:
        return dict(group=group, clip=os.path.basename(vpath), error=str(e)[:200])


def socialdf(kind, n, rnd):
    d = f"E:/SocialDF/{kind}_videos"
    vids = sorted(glob.glob(d + "/*v.mp4"))
    rnd.shuffle(vids)
    jobs = []
    for v in vids:
        sc = os.path.basename(v).split(".fdash")[0]
        a = glob.glob(f"{d}/{glob.escape(sc)}.fdash-*a.m4a")
        if a:
            jobs.append((f"sdf_{kind}", v, a[0]))
        if len(jobs) >= n:
            break
    return jobs


def auc(pos, neg):
    pos = [p for p in pos if p == p]; neg = [q for q in neg if q == q]
    if not pos or not neg:
        return float("nan")
    s = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return s / (len(pos) * len(neg))


if __name__ == "__main__":
    out = sys.argv[1]
    rnd = random.Random(0)
    V = "D:/Capstone Project/Video"
    own = sorted(glob.glob(V + "/AI_Videos/*.mp4")) + [V + "/AI.mp4", V + "/MicrosoftTeams-video.mp4"]
    jobs = socialdf("real", 80, rnd) + socialdf("deepfake", 80, rnd) + [("own_ai", p, p) for p in own]
    with Pool(4) as pool:
        rows = []
        for i, r in enumerate(pool.imap_unordered(features, jobs)):
            rows.append(r)
            if i % 20 == 0:
                print(i, len(jobs), flush=True)
    keys = sorted({k for r in rows for k in r})
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    feats = ["corr0", "corr_max", "lag_s", "cycles_ps", "vel", "face_frac"]
    G = {g: [r for r in rows if r["group"] == g and "corr0" in r] for g in ("sdf_real", "sdf_deepfake", "own_ai")}
    print("usable clips:", {g: len(v) for g, v in G.items()},
          "errors:", sum("error" in r for r in rows))
    for f in feats:
        med = {g: np.nanmedian([r[f] for r in v]) if v else np.nan for g, v in G.items()}
        print(f"{f:10s} median real {med['sdf_real']:.3f} sdf_fake {med['sdf_deepfake']:.3f} own_ai {med['own_ai']:.3f} | "
              f"AUC fake>real {auc([r[f] for r in G['sdf_deepfake']], [r[f] for r in G['sdf_real']]):.3f} "
              f"own_ai>real {auc([r[f] for r in G['own_ai']], [r[f] for r in G['sdf_real']]):.3f}")
