"""
face_data.py — One place that lists every face-crop sample with an identity/video-clean split.

Sources (all under <project>/datasets):
    ff    FaceForensics++ c23   face_ff/{train,val,test}/{real,fake}/<video>_fNNNNN.jpg   (split by FF++ id ranges, see fetch_datasets.ff_split)
    dfdc  DFDC face crops       face_crops/{real,fake}/dfdc_<video>_fNNNNN.jpg            (split by hash of video id 70/15/15)
    fav   FakeAVCeleb-like      face_crops_fav/ (train, val by hash) + face_crops_test_fav/ (test)   (split by speaker id)
    sdf   SocialDF (eval only)  sdf_crops/{real,fake}/<account>__<code>_fNNNNN.jpg        (never trained on)
    reels real Reel faces       sdf_crops/real/alphamotivation0__*  -> REAL hard negatives, train/val by video hash.
                                officialblazequotes is never trained on and stays the held-out real-Reel account.
                                When "reels" is included, "sdf" drops alphamotivation0 so nothing is both train and test.
    kin   Kinetics-700 real    kin_crops/real/<ytid>__<clip>_fNNNNN.jpg (ingest_own_videos.py --kinetics): thousands of
                                ordinary YouTube faces as REAL hard negatives, split by YouTube id 80/10/10
    cdf   Celeb-DF v2           cdf_crops/{real,fake}/cdf_<stem>_fNNNNN.jpg (training/ingest_celebdf.py), split by CELEBRITY
                                per cdf_manifest.csv. The official 518-video test list is separate: cdf_official().
    own   team's own videos     own_crops/{real,fake}/<person>__<video>_fNNNNN.jpg (training/ingest_own_videos.py),
                                split by PERSON hash 70/15/15, so a person is never in two splits

Each sample: (path, label, video_id, source, split)
"""

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent / "datasets"
REEL_TRAIN_ACCOUNT = "alphamotivation0"


def _vid(p: Path) -> str:
    return p.stem.rsplit("_f", 1)[0]


def _bucket(key: str) -> int:
    return int(hashlib.md5(key.encode()).hexdigest(), 16) % 100


def collect(include=("ff", "dfdc", "fav"), ff_train_dir=None):
    """ff_train_dir: use this folder's {real,fake} crops for the FF++ TRAIN split (e.g. face_ff32/train, denser frames);
    FF++ val/test always come from face_ff so evaluation stays comparable."""
    out = []
    if "ff" in include:
        for split in ("train", "val", "test"):
            base = Path(ff_train_dir) if (split == "train" and ff_train_dir) else ROOT / "face_ff" / split
            for name, lab in (("real", 0), ("fake", 1)):
                for p in sorted((base / name).glob("*.jpg")):
                    out.append((str(p), lab, "ff_" + _vid(p), "ff", split))
    if "dfdc" in include:
        for name, lab in (("real", 0), ("fake", 1)):
            for p in sorted((ROOT / "face_crops" / name).glob("dfdc_*.jpg")):
                b = _bucket(_vid(p))
                out.append((str(p), lab, _vid(p), "dfdc", "train" if b < 70 else "val" if b < 85 else "test"))
    if "fav" in include:
        for name, lab in (("real", 0), ("fake", 1)):
            for p in sorted((ROOT / "face_crops_fav" / name).glob("*.jpg")):
                out.append((str(p), lab, _vid(p), "fav", "val" if _bucket(_vid(p)) < 10 else "train"))
            for p in sorted((ROOT / "face_crops_test_fav" / name).glob("*.jpg")):
                out.append((str(p), lab, _vid(p), "fav", "test"))
    if "reels" in include:
        for p in sorted((ROOT / "sdf_crops" / "real").glob(f"{REEL_TRAIN_ACCOUNT}__*.jpg")):
            out.append((str(p), 0, _vid(p), "reels", "val" if _bucket(_vid(p)) < 15 else "train"))
    if "dfd" in include:
        for split in ("train", "val", "test"):
            base = ROOT / "face_dfd" / split
            for name, lab in (("real", 0), ("fake", 1)):
                for p in sorted((base / name).glob("*.jpg")):
                    out.append((str(p), lab, "dfd_" + _vid(p), "dfd", split))
    if "cdf" in include:
        man = _cdf_manifest()
        for name, lab in (("real", 0), ("fake", 1)):
            for p in sorted((ROOT / "cdf_crops" / name).glob("*.jpg")):
                m = man.get(_vid(p))
                if m:
                    out.append((str(p), lab, _vid(p), "cdf", m["split"]))
    if "kin" in include:
        for p in sorted((ROOT / "kin_crops" / "real").glob("*__*.jpg")):
            b = _bucket(p.name.split("__", 1)[0])
            out.append((str(p), 0, _vid(p), "kin", "train" if b < 80 else "val" if b < 90 else "test"))
    if "own" in include:
        for name, lab in (("real", 0), ("fake", 1)):
            for p in sorted((ROOT / "own_crops" / name).glob("*__*.jpg")):
                b = _bucket(p.name.split("__", 1)[0])
                out.append((str(p), lab, _vid(p), "own", "train" if b < 70 else "val" if b < 85 else "test"))
    if "chan" in include:
        # Academic videos pushed through the phone channel (training/make_channel_crops.py); split inherited from ff / cdf
        f = ROOT / "chan_manifest.csv"
        if f.exists():
            import csv
            for r in csv.DictReader(f.open()):
                out.append((r["path"], int(r["label"]), r["video_id"], "chan", r["split"]))
    if "sdf" in include:
        for name, lab in (("real", 0), ("fake", 1)):
            for p in sorted((ROOT / "sdf_crops" / name).glob("*.jpg")):
                if "reels" in include and lab == 0 and p.name.startswith(REEL_TRAIN_ACCOUNT + "__"):
                    continue
                out.append((str(p), lab, _vid(p), "sdf", "test"))
    return out


def _cdf_manifest():
    import csv
    f = ROOT / "cdf_manifest.csv"
    return {r["video_id"]: r for r in csv.DictReader(f.open())} if f.exists() else {}


def cdf_official():
    """Celeb-DF v2 official test list (518 videos) as (path, label, video_id, "cdf_official", "test"). Shares celebrities
    with the rest of Celeb-DF, so only a fair benchmark for models that never trained on Celeb-DF."""
    man = _cdf_manifest()
    out = []
    for name, lab in (("real", 0), ("fake", 1)):
        for p in sorted((ROOT / "cdf_crops" / name).glob("*.jpg")):
            m = man.get(_vid(p))
            if m and m["official_test"] == "True":
                out.append((str(p), lab, _vid(p), "cdf_official", "test"))
    return out
