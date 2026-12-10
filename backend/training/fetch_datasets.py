"""
fetch_datasets.py — Download exactly the subsets needed for training, from open Hugging Face datasets.

Nothing here downloads a whole dataset: zips are read with HTTP range requests (only the members we pick),
the other sources are fetched file by file. Everything lands under  <project>/datasets/ . Resumable
(existing files are skipped).

    python training/fetch_datasets.py ff   --n-real 500 --n-fake 500     # FaceForensics++ c23 videos
    python training/fetch_datasets.py dfdc --n-real 160 --n-fake 400     # DFDC face crops (10 frames each)
    python training/fetch_datasets.py gen  --per-gen 200                  # AI-generated videos (Sora/Veo3/Kling/Wan/Hunyuan/LTX...)
    python training/fetch_datasets.py real                               # real videos for the AI detector (UCF101, Kinetics-mini)
    python training/fetch_datasets.py kinetics --n 1500 --token hf_xxx   # optional: Kinetics-400 (gated: needs your HF token)
    python training/fetch_datasets.py manifest                           # writes ai_manifest.csv and face_clips.csv

Sources (credit them in the report; check each dataset card for terms before redistribution):
    bitmind/FaceForensicsC23, Shironx/DFDC_Opencv_Face_Crops (MIT), aslhlf/Gen_videos,
    nateraw/kinetics-mini, bitmind/UCF101-Videos, liuhuanjim013/kinetics400
"""

import io
import os
import collections
import sys
import csv
import random
import argparse
import threading
import zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from loguru import logger

ROOT = Path(__file__).resolve().parent.parent.parent / "datasets"
# Keep every cache next to the data (the system drive may be full) and avoid Windows symlink issues.
os.environ.setdefault("HF_HOME", str(ROOT / "_hf_cache"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
from huggingface_hub import HfApi, HfFileSystem, hf_hub_download  # noqa: E402
SEED = 42

# AI generators in aslhlf/Gen_videos and the split they are assigned to. Train/val/test are GENERATOR-DISJOINT:
# the test set holds the newest commercial generators the model never sees in training.
GEN_SPLIT = {
    "FastWan2.2-TI2V-5B-FullAttn-Diffusers": "train", "HunyuanVideo-1.5": "train", "LTX-2": "train",
    "LongCat-Video": "train", "Wan2_6": "train", "Kelin2_6": "train",
    "Sora": "val",
    "Sora2": "test", "Veo3_1": "test", "Veo3_1_fast": "test",
}


def _get(repo: str, path: str, dst: Path, token: str = None):
    """Download one file straight to dst (no duplicate copy left in a cache)."""
    if dst.exists():
        return
    tmp_dir = ROOT / "_raw"
    src = Path(hf_hub_download(repo, path, repo_type="dataset", local_dir=str(tmp_dir / repo.replace("/", "__")), token=token))
    dst.parent.mkdir(parents=True, exist_ok=True)
    src.replace(dst)


def _pool(fn, items, workers=8):
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))


# ── FaceForensics++ c23 (zip, range reads) ────────────────────────────────────

class RangeFile(io.RawIOBase):
    """Seekable file over an HTTP URL using large Range blocks, so zipfile can pull single members
    out of a multi-GB remote zip without downloading it."""

    BLOCK = 4 * 1024 * 1024

    def __init__(self, url: str):
        import requests
        self.url, self.s, self.pos = url, requests.Session(), 0
        r = self.s.get(url, headers={"Range": "bytes=0-0"}, timeout=60)
        self.size = int(r.headers["Content-Range"].split("/")[1])
        self._blk_start, self._blk = -1, b""

    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off)
        return self.pos

    def _fetch(self, start, length):
        for attempt in range(4):
            try:
                r = self.s.get(self.url, headers={"Range": f"bytes={start}-{min(self.size, start + length) - 1}"}, timeout=120)
                r.raise_for_status()
                return r.content
            except Exception:
                if attempt == 3:
                    raise
        return b""

    def read(self, n=-1):
        if n < 0:
            n = self.size - self.pos
        n = min(n, self.size - self.pos)
        out = bytearray()
        while n > 0:
            if not (self._blk_start <= self.pos < self._blk_start + len(self._blk)):
                self._blk_start, self._blk = self.pos, self._fetch(self.pos, max(n, self.BLOCK))
            off = self.pos - self._blk_start
            chunk = self._blk[off:off + n]
            out += chunk
            self.pos += len(chunk)
            n -= len(chunk)
        return bytes(out)


FF_URL = "https://huggingface.co/datasets/bitmind/FaceForensicsC23/resolve/main/FaceForensics++_C23.zip"


def fetch_ff(n_real: int, n_fake: int):
    rng = random.Random(SEED)
    z0 = zipfile.ZipFile(RangeFile(FF_URL))
    names = {"real": [], "fake": []}
    for i in z0.infolist():
        if i.filename.endswith(".mp4"):
            names["real" if "/real/" in i.filename else "fake"].append(i.filename)
    jobs = []
    for label, n in (("real", n_real), ("fake", n_fake)):
        out = ROOT / "ff_c23" / label
        out.mkdir(parents=True, exist_ok=True)
        jobs += [(name, out / Path(name).name) for name in rng.sample(sorted(names[label]), min(n, len(names[label])))]
    local = threading.local()
    done = [0]

    def one(job):
        name, dst = job
        if dst.exists():
            return
        if not hasattr(local, "z"):
            local.z = zipfile.ZipFile(RangeFile(FF_URL))
        dst.write_bytes(local.z.read(name))
        done[0] += 1
        if done[0] % 50 == 0:
            logger.info(f"ff: {done[0]}/{len(jobs)}")

    _pool(one, jobs, workers=6)
    logger.info("ff done")


# ── DFDC face crops (npz, 10 frames each) ─────────────────────────────────────

def fetch_dfdc(n_real: int, n_fake: int):
    api = HfApi()
    files = [f.path for f in api.list_repo_tree("Shironx/DFDC_Opencv_Face_Crops", repo_type="dataset", recursive=True)
             if f.path.endswith(".npz")]
    rng = random.Random(SEED)
    sel = {"real": [p for p in files if "REAL" in p], "fake": [p for p in files if "FAKE" in p]}
    for label, n in (("real", n_real), ("fake", n_fake)):
        rng.shuffle(sel[label])
        out = ROOT / "face_crops" / label
        out.mkdir(parents=True, exist_ok=True)

        def one(p, out=out):
            vid = "dfdc_" + Path(p).stem
            if (out / f"{vid}_f00000.jpg").exists():
                return
            tmp = ROOT / "_raw" / ("dfdc_" + Path(p).name)
            _get("Shironx/DFDC_Opencv_Face_Crops", p, tmp)
            arr = np.load(tmp)["frames"]
            tmp.unlink(missing_ok=True)
            if arr.max() <= 1.5:
                arr = arr * 255.0
            for k, fr in enumerate(np.clip(arr, 0, 255).astype(np.uint8)):
                # Crops were made with OpenCV; stored as RGB. cv2.imwrite expects BGR.
                cv2.imwrite(str(out / f"{vid}_f{k:05d}.jpg"), cv2.cvtColor(fr, cv2.COLOR_RGB2BGR),
                            [cv2.IMWRITE_JPEG_QUALITY, 95])

        _pool(one, sel[label][:n])
        logger.info(f"dfdc {label}: {min(n, len(sel[label]))} videos")


# ── AI-generated videos (aslhlf/Gen_videos, file by file) ─────────────────────

def fetch_gen(per_gen: int):
    api = HfApi()
    tree = [f.path for f in api.list_repo_tree("aslhlf/Gen_videos", repo_type="dataset", recursive=True)
            if f.path.endswith(".mp4")]
    rng = random.Random(SEED)
    for gen, split in GEN_SPLIT.items():
        paths = sorted(p for p in tree if p.split("/")[0] == gen)
        pick = rng.sample(paths, min(per_gen, len(paths)))
        out = ROOT / "ai" / "fake" / gen
        out.mkdir(parents=True, exist_ok=True)

        def one(p, out=out):
            _get("aslhlf/Gen_videos", p, out / Path(p).name)

        _pool(one, pick)
        logger.info(f"gen {gen} [{split}]: {len(pick)} videos")


# ── Real videos for the AI detector ───────────────────────────────────────────

def fetch_real():
    api = HfApi()
    out = ROOT / "ai" / "real"
    # UCF101 (.avi) and Kinetics-mini (.mp4): open, small
    for repo, sub, exts in (("bitmind/UCF101-Videos", "ucf101", (".avi",)), ("nateraw/kinetics-mini", "kinetics_mini", (".mp4",))):
        files = [f.path for f in api.list_repo_tree(repo, repo_type="dataset", recursive=True) if f.path.endswith(exts)]
        d = out / sub
        d.mkdir(parents=True, exist_ok=True)

        def one(p, repo=repo, d=d):
            _get(repo, p, d / (p.replace("\\", "_").replace("/", "_")))

        _pool(one, files)
        logger.info(f"real {sub}: {len(files)} videos")


def fetch_kinetics(n: int, token: str):
    """Kinetics-400 (liuhuanjim013) is gated=auto: accept the terms on its HF page with your account first."""
    api = HfApi(token=token)
    files = [f.path for f in api.list_repo_tree("liuhuanjim013/kinetics400", repo_type="dataset", recursive=True)
             if f.path.endswith(".mp4")]
    random.Random(SEED).shuffle(files)
    d = ROOT / "ai" / "real" / "kinetics400"
    d.mkdir(parents=True, exist_ok=True)

    def one(p):
        _get("liuhuanjim013/kinetics400", p, d / p.replace("/", "_"), token=token)

    _pool(one, files[:n])
    logger.info(f"kinetics400: {min(n, len(files))} videos")


def fetch_kinetics700(parts, per_class: int):
    """Diverse real YouTube clips (cooking, food, objects, animals, scenery...) from Kinetics-700 zips, read by range
    requests. Saved as <class>__<name>.mp4 so the manifest can split by whole content class."""
    rng = random.Random(SEED)
    out = ROOT / "ai" / "real" / "kinetics700"
    out.mkdir(parents=True, exist_ok=True)
    for part in parts:
        url = f"https://huggingface.co/datasets/atalaydenknalbant/Kinetics-700/resolve/main/Kinetics700_part_{part:03d}.zip"
        z0 = zipfile.ZipFile(RangeFile(url))
        by_cls = {}
        for i in z0.infolist():
            if i.is_dir() or not i.filename.lower().endswith((".mp4", ".webm", ".mkv")):
                continue
            segs = i.filename.split("/")
            cls = segs[-2] if len(segs) >= 3 else "unlabelled"
            by_cls.setdefault(cls, []).append(i.filename)
        jobs = []
        for cls, names in by_cls.items():
            for nm in rng.sample(sorted(names), min(per_class, len(names))):
                jobs.append((nm, out / f"{cls.replace(' ', '_')}__{Path(nm).name}"))
        local = threading.local()

        def one(job, url=url):
            nm, dst = job
            if dst.exists():
                return
            if getattr(local, "url", None) != url:
                local.z, local.url = zipfile.ZipFile(RangeFile(url)), url
            dst.write_bytes(local.z.read(nm))

        _pool(one, jobs, workers=6)
        logger.info(f"kinetics700 part {part}: {len(jobs)} clips from {len(by_cls)} classes")


# ── FF++ identity-disjoint split + more fakes (every manipulation method) ───────

def ff_split(stem: str):
    """FF++ names: real '123', fake '123_456' (target_source). Identity-disjoint by id range, so no person appears in
    two splits: ids 0-719 train, 720-859 val, 860-999 test. Pairs spanning two ranges are discarded (None)."""
    ids = [int(x) for x in stem.split("_")[:2] if x.isdigit()]
    if not ids:
        return None
    sp = {("train" if i < 720 else "val" if i < 860 else "test") for i in ids}
    return sp.pop() if len(sp) == 1 else None


def fetch_ff2(n_fake: int, n_real: int):
    """More FF++ c23 videos. Fakes are picked by zip ENTRY (the zip repeats names across methods; the first downloader
    overwrote them), stored as <name>__<k>.mp4 so each manipulation method's fake is kept. Only identity-clean pairs
    (see ff_split) are used."""
    rng = random.Random(SEED + 1)
    z0 = zipfile.ZipFile(RangeFile(FF_URL))
    pools = {"fake": [], "real": []}
    for i in z0.infolist():
        if i.filename.endswith(".mp4") and ff_split(Path(i.filename).stem):
            pools["fake" if "/fake/" in i.filename else "real"].append(i)
    jobs = []
    for label, n in (("fake", n_fake), ("real", n_real)):
        out = ROOT / "ff_c23" / label
        out.mkdir(parents=True, exist_ok=True)
        pool = pools[label]
        rng.shuffle(pool)
        for k, info in enumerate(pool[:n]):
            stem = Path(info.filename).stem
            jobs.append((info.header_offset, out / (f"{stem}__{k}.mp4" if label == "fake" else f"{stem}.mp4")))
    local = threading.local()
    done = [0]

    def one(job):
        offset, dst = job
        if dst.exists():
            return
        if not hasattr(local, "idx"):
            local.z = zipfile.ZipFile(RangeFile(FF_URL))
            local.idx = {i.header_offset: i for i in local.z.infolist()}
        dst.write_bytes(local.z.read(local.idx[offset]))
        done[0] += 1
        if done[0] % 100 == 0:
            logger.info(f"ff2: {done[0]}/{len(jobs)}")

    _pool(one, jobs, workers=6)
    logger.info(f"ff2 done: {len(jobs)} files")


# ── FakeAVCeleb face crops (HF: thenewsupercell/with_id_celeb-df-image-dataset; despite the name it is FakeAVCeleb-like:
#    faceswap + Wav2Lip lip-sync fakes, VoxCeleb ids). Identity-disjoint split by the idNNNNN in the file name. ──────────

def fetch_fav(frames_per_video: int):
    import io
    import pyarrow.parquet as pq
    repo = "thenewsupercell/with_id_celeb-df-image-dataset"
    api = HfApi()
    parts = [f.path for f in api.list_repo_tree(repo, repo_type="dataset", recursive=True) if f.path.endswith(".parquet")]
    seen = {}
    rows = []
    for path in parts:
        local = hf_hub_download(repo, path, repo_type="dataset")
        pf = pq.ParquetFile(local)
        for g in range(pf.num_row_groups):
            for r in pf.read_row_group(g).to_pylist():
                name = r["original_file_name"]
                if seen.get(name, 0) >= frames_per_video:
                    continue
                seen[name] = seen.get(name, 0) + 1
                rows.append((name, r["label"], r["image"]["bytes"]))
    import re
    ids = sorted({m.group(1) for n, _, _ in rows if (m := re.search(r"(id\d+)", n))})
    rng = random.Random(SEED)
    rng.shuffle(ids)
    n = len(ids)
    id_split = {i: ("test" if k < 0.20 * n else "val" if k < 0.30 * n else "train") for k, i in enumerate(ids)}
    count = collections.Counter()
    for name, label, b in rows:
        m = re.search(r"(id\d+)", name)
        sp = id_split.get(m.group(1), "train") if m else "train"
        base = ROOT / ("face_crops_test_fav" if sp == "test" else "face_crops_fav")
        d = base / ("fake" if str(label).lower() == "fake" else "real")
        d.mkdir(parents=True, exist_ok=True)
        k = count[name]
        count[name] += 1
        (d / f"fav_{Path(name).stem}_f{k:05d}.jpg").write_bytes(b)
    logger.info(f"fav: {len(rows)} crops, {len(seen)} videos, {n} identities (identity-disjoint split)")


# ── Manifests ─────────────────────────────────────────────────────────────────

def build_manifests():
    rng = random.Random(SEED)
    rows = []   # path,label,group,source,split
    # AI fakes: generator-disjoint split
    for gen, split in GEN_SPLIT.items():
        for p in sorted((ROOT / "ai" / "fake" / gen).glob("*.mp4")):
            rows.append((str(p), 1, f"{gen}/{p.stem}", gen, split))
    # Real: split per video, stratified by source (70/10/20); also include FF++ real videos
    real_files = []
    for sub in ("ucf101", "kinetics_mini", "kinetics400"):
        real_files += [(p, sub) for p in sorted((ROOT / "ai" / "real" / sub).glob("*")) if p.is_file()]
    real_files += [(p, "ff_real") for p in sorted((ROOT / "ff_c23" / "real").glob("*.mp4"))]
    own = ROOT.parent / "own_clips" / "real"
    if own.exists():
        real_files += [(p, "own_real") for p in sorted(own.glob("*")) if p.suffix.lower() in (".mp4", ".mov", ".webm")]
    # SocialDF real Reels (downloaded separately to E:\SocialDF with yt-dlp). Account-aware split so the
    # test set is a DIFFERENT account from training: alphamotivation0 -> train/val, officialblazequotes -> test.
    sdf = Path(os.environ.get("SOCIALDF_DIR", "E:/SocialDF"))
    if (sdf / "real.csv").exists() and (sdf / "real_videos").exists():
        import re
        acct_of, cur = {}, None
        for line in open(sdf / "real.csv", encoding="utf-8", errors="ignore"):
            line = line.strip().strip('"')
            if not line:
                continue
            if line.startswith("http"):
                m = re.search(r"instagram\.com/(?:p|reel)/([\w-]+)", line)
                if m and cur:
                    acct_of[m.group(1)] = cur
            else:
                cur = line
        sdf_rows = []
        for f in sorted((sdf / "real_videos").glob("*v.mp4")):          # video-only streams (no ffmpeg merge needed)
            m = re.match(r"real_([\w-]+?)\.fdash", f.name)
            acct = acct_of.get(m.group(1)) if m else None
            if acct:
                sdf_rows.append((f, acct))
        train_pool = [f for f, a in sdf_rows if a != "officialblazequotes"]
        rng.shuffle(train_pool)
        for i, f in enumerate(train_pool):
            rows.append((str(f), 0, f"socialdf/{f.stem}", "socialdf_real_alphamotivation0", "train" if i < 0.85 * len(train_pool) else "val"))
        for f, a in sdf_rows:
            if a == "officialblazequotes":
                rows.append((str(f), 0, f"socialdf/{f.stem}", "socialdf_real_officialblazequotes(UNSEEN account)", "test"))
        logger.info(f"socialdf real: {len(sdf_rows)} videos")
    k7 = sorted((ROOT / "ai" / "real" / "kinetics700").glob("*__*"))
    if k7:
        classes = sorted({f.name.split("__")[0] for f in k7})
        rng.shuffle(classes)
        n_cls = len(classes)
        cls_split = {c: ("test" if i < 0.20 * n_cls else ("val" if i < 0.30 * n_cls else "train")) for i, c in enumerate(classes)}
        for f in k7:
            c = f.name.split("__")[0]
            rows.append((str(f), 0, f"kinetics700/{c}/{f.stem}", "kinetics700_real(unseen CONTENT class)" if cls_split[c] == "test" else "kinetics700_real", cls_split[c]))
        logger.info(f"kinetics700: {len(k7)} clips, {n_cls} classes (class-disjoint split)")
    by_src = {}
    for p, s in real_files:
        by_src.setdefault(s, []).append(p)
    for s, ps in by_src.items():
        rng.shuffle(ps)
        n = len(ps)
        for i, p in enumerate(ps):
            split = "train" if i < 0.70 * n else ("val" if i < 0.80 * n else "test")
            rows.append((str(p), 0, f"{s}/{p.stem}", s, split))
    with open(ROOT / "ai_manifest.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["path", "label", "group", "source", "split"])
        w.writerows(rows)
    import collections
    c = collections.Counter((r[4], r[1]) for r in rows)
    logger.info(f"ai_manifest.csv: {len(rows)} rows | (split,label) counts: {dict(sorted(c.items()))}")

    # Face-deepfake clips (FF++): split by video id; the same id never appears in two splits
    frows = []
    for label, name in ((0, "real"), (1, "fake")):
        ps = sorted((ROOT / "ff_c23" / name).glob("*.mp4"))
        rng.shuffle(ps)
        for i, p in enumerate(ps):
            split = "train" if i < 0.70 * len(ps) else ("val" if i < 0.85 * len(ps) else "test")
            frows.append((str(p), label, p.stem + f"_{name}", "ff_c23_" + name, split))
    with open(ROOT / "face_clips.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["video_path", "label", "video_id", "source", "split"])
        w.writerows(frows)
    logger.info(f"face_clips.csv: {len(frows)} rows")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ff"); a.add_argument("--n-real", type=int, default=500); a.add_argument("--n-fake", type=int, default=500)
    a = sub.add_parser("dfdc"); a.add_argument("--n-real", type=int, default=160); a.add_argument("--n-fake", type=int, default=400)
    a = sub.add_parser("gen"); a.add_argument("--per-gen", type=int, default=200)
    sub.add_parser("real")
    a = sub.add_parser("kinetics"); a.add_argument("--n", type=int, default=1500); a.add_argument("--token", required=True)
    a = sub.add_parser("k700"); a.add_argument("--parts", type=int, nargs="+", default=[3, 6, 9, 12, 15, 18, 21]); a.add_argument("--per-class", type=int, default=6)
    a = sub.add_parser("ff2"); a.add_argument("--n-fake", type=int, default=2200); a.add_argument("--n-real", type=int, default=400)
    a = sub.add_parser("fav"); a.add_argument("--frames-per-video", type=int, default=6)
    sub.add_parser("manifest")
    args = ap.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    {"ff": lambda: fetch_ff(args.n_real, args.n_fake), "dfdc": lambda: fetch_dfdc(args.n_real, args.n_fake),
     "gen": lambda: fetch_gen(args.per_gen), "real": fetch_real,
     "kinetics": lambda: fetch_kinetics(args.n, args.token), "k700": lambda: fetch_kinetics700(args.parts, args.per_class),
     "ff2": lambda: fetch_ff2(args.n_fake, args.n_real), "fav": lambda: fetch_fav(args.frames_per_video),
     "manifest": build_manifests}[args.cmd]()


if __name__ == "__main__":
    main()
