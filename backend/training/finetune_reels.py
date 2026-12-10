"""
finetune_reels.py — Domain-adapt the EfficientNet-B4 detector to screen-captured Reels/Shorts.

Why this exists: the Celeb-DF v2 checkpoint is only ever evaluated on Celeb-DF-like crops. Reels are
re-encoded (H.264, low bitrate), rescaled to the phone screen, captured via MediaProjection and JPEG'd
again. This script trains on face crops that went through that exact chain, replays Celeb-DF crops so the
model does not forget the manipulation cues, and selects the checkpoint on REEL validation data only.

Data layout (produce it with: python evaluation/evaluate_reels.py --manifest clips.csv --save-crops crops/):
    crops/real/<video_id>_f00012.jpg      authentic reel faces   (include beauty filters, low light, ...)
    crops/fake/<video_id>_f00012.jpg      deepfake reel faces

Validation is split by video_id (never by frame), otherwise neighbouring frames leak and the score is meaningless.

Run (from backend/):
    python training/finetune_reels.py --reel-crops crops --celeb-manifest ../datasets/celeb_df_faces_cache/manifest.json
"""

import sys
import json
import random
import argparse
from pathlib import Path
from datetime import datetime
from collections import defaultdict

import cv2
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
import albumentations as A
from albumentations.pytorch import ToTensorV2
from sklearn.metrics import roc_auc_score, roc_curve, balanced_accuracy_score
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings, get_device  # noqa: E402
from detection.deepfake_model import EfficientNetDeepfakeClassifier  # noqa: E402

MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]


def train_transforms(size: int) -> A.Compose:
    """Emulates: reel re-encode -> screen scale -> screen capture JPEG, on top of mild geometry."""
    return A.Compose([
        A.HorizontalFlip(p=0.5),
        A.Affine(scale=(0.92, 1.08), translate_percent=(-0.03, 0.03), rotate=(-8, 8), p=0.5),
        A.Downscale(scale_range=(0.35, 0.8),
                    interpolation_pair={"downscale": cv2.INTER_AREA, "upscale": cv2.INTER_LINEAR}, p=0.7),
        A.ImageCompression(quality_range=(25, 85), p=0.8),
        A.OneOf([A.GaussianBlur(blur_limit=(3, 5)), A.MotionBlur(blur_limit=(3, 7))], p=0.35),
        A.GaussNoise(std_range=(0.01, 0.05), p=0.3),
        A.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.25, hue=0.05, p=0.5),
        A.ImageCompression(quality_range=(50, 95), p=0.4),   # second JPEG: capture -> upload chain
        A.Resize(size, size),
        A.Normalize(mean=MEAN, std=STD),
        ToTensorV2(),
    ])


def eval_transforms(size: int) -> A.Compose:
    return A.Compose([A.Resize(size, size), A.Normalize(mean=MEAN, std=STD), ToTensorV2()])


class CropDataset(Dataset):
    def __init__(self, samples, transform):
        self.samples, self.transform = samples, transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, i):
        path, label, _group, _domain = self.samples[i]
        img = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
        return self.transform(image=img)["image"], torch.tensor(float(label))


def video_group(path: Path) -> str:
    return path.stem.rsplit("_f", 1)[0]


def collect_reel_samples(root: Path):
    out = []
    for name, label in (("real", 0), ("fake", 1)):
        for p in sorted((root / name).glob("*.jpg")):
            out.append((str(p), label, f"reel:{video_group(p)}", "reel"))
    return out


def collect_celeb_samples(manifest_path: Path, per_class: int, seed: int):
    manifest = json.loads(manifest_path.read_text())
    rng = random.Random(seed)
    out = []
    for name, label in (("real", 0), ("fake", 1)):
        paths = list(manifest.get(name, []))
        rng.shuffle(paths)
        out += [(p, label, f"celeb:{video_group(Path(p))}", "celeb") for p in paths[:per_class]]
    return out


def split_reels_by_video(samples, val_frac: float, seed: int):
    groups = defaultdict(list)
    for s in samples:
        groups[(s[1], s[2])].append(s)
    rng = random.Random(seed)
    train, val = [], []
    for label in (0, 1):
        keys = [k for k in groups if k[0] == label]
        rng.shuffle(keys)
        n_val = max(1, int(round(len(keys) * val_frac)))
        if len(keys) - n_val < 1:
            sys.exit(f"Need at least 2 distinct videos with label {label} to split by video; got {len(keys)}.")
        for i, k in enumerate(keys):
            (val if i < n_val else train).extend(groups[k])
    return train, val


def set_trainable(model: EfficientNetDeepfakeClassifier, unfreeze_blocks: int):
    for p in model.backbone.parameters():
        p.requires_grad = unfreeze_blocks < 0
    if unfreeze_blocks >= 0:
        for blk in list(model.backbone.blocks)[len(model.backbone.blocks) - unfreeze_blocks:]:
            for p in blk.parameters():
                p.requires_grad = True
        for name in ("conv_head", "bn2"):
            for p in getattr(model.backbone, name).parameters():
                p.requires_grad = True
    for p in model.classifier.parameters():
        p.requires_grad = True


def train_mode_keep_frozen_bn_eval(model: nn.Module):
    """Frozen BatchNorm layers must keep their running statistics (updating them on a batch is what
    silently damaged the old v1.1 checkpoint)."""
    model.train()
    for m in model.modules():
        if isinstance(m, (nn.BatchNorm2d, nn.BatchNorm1d)) and not any(p.requires_grad for p in m.parameters()):
            m.eval()


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    probs, labels = [], []
    for x, y in loader:
        probs += torch.sigmoid(model(x.to(device)).squeeze(1)).float().cpu().tolist()
        labels += y.tolist()
    return np.array(labels), np.array(probs)


def val_metrics(y, p):
    if len(np.unique(y)) < 2:
        return {"auc": float("nan"), "bal_acc": float("nan"), "thr_5fpr": 0.5, "tpr_5fpr": float("nan")}
    fpr, tpr, thr = roc_curve(y, p)
    ok = np.where(fpr <= 0.05)[0]
    i = ok[-1]
    return {
        "auc": float(roc_auc_score(y, p)),
        "bal_acc": float(balanced_accuracy_score(y, (p >= 0.5).astype(int))),
        "thr_5fpr": float(min(thr[i], 1.0)),  # roc_curve's first threshold is +inf
        "tpr_5fpr": float(tpr[i]),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reel-crops", required=True, help="dir containing real/ and fake/ face crops from reels")
    ap.add_argument("--celeb-manifest", default=None, help="Celeb-DF crop cache manifest.json (replay data)")
    ap.add_argument("--celeb-per-class", type=int, default=3000)
    ap.add_argument("--base-ckpt", default=settings.MODEL_PATH)
    ap.add_argument("--out", default=str(Path(settings.MODEL_PATH).with_name("deepfake_efficientnet_b4_reels.pth")))
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=5e-5)
    ap.add_argument("--unfreeze-blocks", type=int, default=3, help="last N backbone stages to train; -1 = all")
    ap.add_argument("--val-frac", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    device = torch.device(get_device())
    size = settings.MODEL_INPUT_SIZE

    reel = collect_reel_samples(Path(args.reel_crops))
    if not reel:
        sys.exit(f"No crops found under {args.reel_crops}/real and /fake")
    reel_train, reel_val = split_reels_by_video(reel, args.val_frac, args.seed)
    celeb = collect_celeb_samples(Path(args.celeb_manifest), args.celeb_per_class, args.seed) if args.celeb_manifest else []
    train = reel_train + celeb
    logger.info(f"train: {len(reel_train)} reel + {len(celeb)} celeb-replay | val (reels, video-disjoint): {len(reel_val)}")

    # Each (domain, label) cell gets equal expected mass; reel cells x2 so they dominate.
    cell = defaultdict(int)
    for s in train:
        cell[(s[3], s[1])] += 1
    weights = [(2.0 if s[3] == "reel" else 1.0) / cell[(s[3], s[1])] for s in train]
    sampler = WeightedRandomSampler(weights, num_samples=len(train), replacement=True)

    train_loader = DataLoader(CropDataset(train, train_transforms(size)), batch_size=args.batch, sampler=sampler, num_workers=0)
    val_loader = DataLoader(CropDataset(reel_val, eval_transforms(size)), batch_size=args.batch * 2, shuffle=False, num_workers=0)

    model = EfficientNetDeepfakeClassifier(pretrained=not Path(args.base_ckpt).exists())
    if Path(args.base_ckpt).exists():
        ck = torch.load(args.base_ckpt, map_location="cpu", weights_only=True)
        model.load_state_dict(ck.get("model_state_dict", ck), strict=True)
        logger.info(f"Loaded base weights: {args.base_ckpt}")
    model.classifier[-1] = nn.Identity()          # train on logits (BCEWithLogits)
    model.to(device)
    set_trainable(model, args.unfreeze_blocks)

    head_params = list(model.classifier.parameters())
    head_ids = {id(p) for p in head_params}
    body_params = [p for p in model.parameters() if p.requires_grad and id(p) not in head_ids]
    opt = torch.optim.AdamW(
        [{"params": body_params, "lr": args.lr}, {"params": head_params, "lr": args.lr * 5}], weight_decay=1e-2
    )
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs, eta_min=1e-7)
    crit = nn.BCEWithLogitsLoss()
    scaler = torch.amp.GradScaler("cuda") if device.type == "cuda" else None

    # Baseline before any update: tells you how far the Celeb-DF checkpoint is from usable on reels.
    y0, p0 = evaluate(model, val_loader, device)
    logger.info(f"BEFORE fine-tune on reel val: {val_metrics(y0, p0)}")

    best, history = -1.0, []
    for epoch in range(1, args.epochs + 1):
        train_mode_keep_frozen_bn_eval(model)
        run = 0.0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device).unsqueeze(1)
            opt.zero_grad()
            if scaler:
                with torch.amp.autocast("cuda"):
                    loss = crit(model(x), y)
                scaler.scale(loss).backward()
                scaler.unscale_(opt)
                nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(opt); scaler.update()
            else:
                loss = crit(model(x), y)
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
            run += loss.item()
        sched.step()
        yv, pv = evaluate(model, val_loader, device)
        m = val_metrics(yv, pv)
        history.append({"epoch": epoch, "train_loss": run / max(1, len(train_loader)), **m})
        logger.info(f"epoch {epoch}/{args.epochs} loss={history[-1]['train_loss']:.4f} reel-val {m}")
        score = m["auc"] if not np.isnan(m["auc"]) else m["bal_acc"]
        if score > best:
            best = score
            model.classifier[-1] = nn.Sigmoid()
            torch.save({
                "model_state_dict": model.state_dict(),
                "epoch": epoch,
                "val_auc_reels": m["auc"],
                "val_bal_acc_reels": m["bal_acc"],
                "thr_at_5pct_fpr_reels": m["thr_5fpr"],
                "n_train_reel": len(reel_train), "n_train_celeb_replay": len(celeb), "n_val_reel": len(reel_val),
                "base_ckpt": str(args.base_ckpt),
                "timestamp": datetime.now().isoformat(),
            }, args.out)
            model.classifier[-1] = nn.Identity()
            logger.info(f"  saved {args.out}")

    Path(args.out).with_suffix(".history.json").write_text(json.dumps(history, indent=2))
    logger.info(f"Done. Best reel-val score {best:.4f}. Re-run evaluate_reels.py with MODEL_PATH={args.out} on HELD-OUT clips.")


if __name__ == "__main__":
    main()
