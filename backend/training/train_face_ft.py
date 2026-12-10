"""
train_face_ft.py — Face-deepfake detector: CLIP ViT image encoder with only its LayerNorm layers fine-tuned + a linear head.

Why: tuning just the LayerNorms of a frozen CLIP encoder (GenD, arXiv 2508.06248) keeps CLIP's general features
(good cross-dataset generalisation) while adapting them to face-swap artefacts. Much stronger than a linear probe on
frozen embeddings, and it fits in 4 GB VRAM (fp16 + gradient checkpointing, ~0.1% of weights trained).

    python -I training/train_face_ft.py                       # ViT-B-16, 8 epochs
    python -I training/train_face_ft.py --epochs 12 --samples 32000

Data: training/face_data.collect() — identity/video-clean train/val/test splits of FF++ c23, DFDC, FakeAVCeleb-like (fav);
SocialDF is zero-shot (test only). Each epoch draws a balanced sample: equal weight per (source, label) cell.
Model selection: mean per-source VAL video AUC. Threshold: 5% FPR on VAL videos (never on test).
Reports per-source TEST video-level AUC / balanced accuracy / TPR@5%FPR, same format as train_face_clip.py.
Saves models/face_clip_ft.pt  {"ln_head_state", "clip_model_name", "clip_pretrained", "thr", "metrics", ...}
"""

import io
import sys
import random
import argparse
from pathlib import Path
from datetime import datetime

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import open_clip
from PIL import Image, ImageFilter
from loguru import logger
from sklearn.metrics import roc_auc_score, roc_curve
from torch.utils.data import Dataset, DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from training.face_data import collect  # noqa: E402
from training.train_face_clip import video_level, summarize  # noqa: E402

CLIP_MEAN = (0.48145466, 0.4578275, 0.40821073)
CLIP_STD = (0.26862954, 0.26130258, 0.27577711)


class FaceCLIP(nn.Module):
    """CLIP visual encoder (LayerNorms trainable) -> L2-normalised embedding -> linear logit."""

    def __init__(self, clip_name="ViT-B-16", pretrained="openai", unfreeze_last=0):
        super().__init__()
        model, _, _ = open_clip.create_model_and_transforms(clip_name, pretrained=pretrained)
        self.visual = model.visual
        del model
        dim = self.visual.output_dim
        self.head = nn.Linear(dim, 1)
        for n, p in self.visual.named_parameters():
            p.requires_grad = isinstance(self._module_of(n), nn.LayerNorm)
        self.block_params = []
        if unfreeze_last:   # also train every weight of the last N transformer blocks (low lr, see --block-lr)
            for blk in self.visual.transformer.resblocks[-unfreeze_last:]:
                for p in blk.parameters():
                    if not p.requires_grad:
                        p.requires_grad = True
                        self.block_params.append(p)

    def _module_of(self, param_name):
        mod = self.visual
        for part in param_name.split(".")[:-1]:
            mod = getattr(mod, part)
        return mod

    def forward(self, x):
        f = self.visual(x)
        f = f / f.norm(dim=-1, keepdim=True)
        return self.head(f).squeeze(-1)

    def trainable_state(self):
        sd = self.state_dict()
        keep = {n for n, p in self.named_parameters() if p.requires_grad}
        return {k: v for k, v in sd.items() if k in keep or k.startswith("head.") or ("ln" in k or "norm" in k)}


def to_tensor(img: Image.Image, size=224):
    img = img.resize((size, size), Image.BICUBIC)
    a = np.asarray(img, dtype=np.float32) / 255.0
    a = (a - CLIP_MEAN) / CLIP_STD
    return torch.from_numpy(a.transpose(2, 0, 1).copy()).float()


def social_media_aug(img: Image.Image):
    """Re-upload look: flips, small crops, down/up-scaling, blur, colour shifts and JPEG re-compression."""
    if random.random() < 0.5:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    w, h = img.size
    if random.random() < 0.5:
        s = random.uniform(0.85, 1.0)
        cw, ch = int(w * s), int(h * s)
        x0, y0 = random.randint(0, w - cw), random.randint(0, h - ch)
        img = img.crop((x0, y0, x0 + cw, y0 + ch))
    if random.random() < 0.4:
        s = random.uniform(0.35, 0.8)
        img = img.resize((max(32, int(img.width * s)), max(32, int(img.height * s))), Image.BILINEAR)
    if random.random() < 0.25:
        img = img.filter(ImageFilter.GaussianBlur(random.uniform(0.3, 1.4)))
    if random.random() < 0.3:
        a = np.asarray(img, np.float32)
        a = a * random.uniform(0.8, 1.2) + random.uniform(-20, 20)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if random.random() < 0.7:
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=random.randint(30, 92))
        buf.seek(0)
        img = Image.open(buf).convert("RGB")
    return img


def reel_aug(img: Image.Image):
    """Extra Reel/Shorts look (--reel-aug): beauty smoothing or sharpening, text/sticker overlays, letterbox bars,
    downscale to a 720p-face size and a second re-compression. Applied before social_media_aug."""
    from PIL import ImageDraw
    if random.random() < 0.3:      # beauty filter: skin smoothing
        img = img.filter(ImageFilter.MedianFilter(3) if random.random() < 0.5 else ImageFilter.SMOOTH_MORE)
    elif random.random() < 0.25:   # in-app sharpening
        img = img.filter(ImageFilter.UnsharpMask(radius=random.uniform(1, 2.5), percent=random.randint(60, 160), threshold=2))
    if random.random() < 0.25:     # caption / sticker partly over the face crop
        d = ImageDraw.Draw(img)
        w, h = img.size
        y = random.choice([random.randint(0, h // 5), random.randint(h * 3 // 4, h - 8)])
        x0 = random.randint(0, w // 3)
        colour = tuple(random.choice([(255, 255, 255), (0, 0, 0), (255, 220, 0), (255, 60, 90)]))
        if random.random() < 0.5:
            d.rectangle((x0, y, x0 + random.randint(w // 4, w * 2 // 3), y + random.randint(8, h // 7)), fill=colour)
        else:
            d.text((x0, y), random.choice(["LOL", "wait for it", "#fyp", "part 2", "WOW"]), fill=colour)
    if random.random() < 0.15:     # letterbox bars from 9:16 <-> 16:9 re-framing
        a = np.asarray(img).copy()
        bar = random.randint(4, a.shape[0] // 8)
        a[:bar], a[-bar:] = 0, 0
        img = Image.fromarray(a)
    if random.random() < 0.3:      # double compression: platform transcode then screen capture
        for q in (random.randint(55, 85), random.randint(40, 80)):
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=q, subsampling=2)
            buf.seek(0)
            img = Image.open(buf).convert("RGB")
    return img


def light_aug(img: Image.Image):
    """For crops that already went through the phone channel (source "chan"): geometry/colour only, one mild JPEG."""
    if random.random() < 0.5:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    w, h = img.size
    if random.random() < 0.4:
        s = random.uniform(0.88, 1.0)
        cw, ch = int(w * s), int(h * s)
        x0, y0 = random.randint(0, w - cw), random.randint(0, h - ch)
        img = img.crop((x0, y0, x0 + cw, y0 + ch))
    if random.random() < 0.3:
        a = np.asarray(img, np.float32)
        a = a * random.uniform(0.85, 1.15) + random.uniform(-15, 15)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if random.random() < 0.3:
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=random.randint(60, 92))
        buf.seek(0)
        img = Image.open(buf).convert("RGB")
    return img


class Crops(Dataset):
    def __init__(self, paths, labels, train, reel=False, srcs=None):
        self.paths, self.labels, self.train, self.reel, self.srcs = paths, labels, train, reel, srcs

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        img = Image.open(self.paths[i]).convert("RGB")
        if self.train:
            if self.srcs is not None and self.srcs[i] == "chan":
                img = light_aug(img)
            else:
                if self.reel:
                    img = reel_aug(img)
                img = social_media_aug(img)
        return to_tensor(img), np.float32(self.labels[i])


@torch.no_grad()
def predict(model, paths, device, bs, workers):
    dl = DataLoader(Crops(paths, np.zeros(len(paths)), False), batch_size=bs, num_workers=workers)
    out = []
    model.eval()
    for x, _ in dl:
        with torch.autocast("cuda", dtype=torch.float16, enabled=device == "cuda"):
            out.append(torch.sigmoid(model(x.to(device, non_blocking=True))).float().cpu().numpy())
    return np.concatenate(out)


def balanced_epoch(idx_by_cell, n, weights=None):
    """n indices drawn per (source,label) cell, equal by default, or proportional to weights[source]."""
    weights = weights or {}
    cells = [(k, c) for k, c in idx_by_cell.items() if len(c)]
    tot = sum(weights.get(k[0], 1.0) for k, _ in cells)
    out = []
    for k, c in cells:
        per = max(1, int(n * weights.get(k[0], 1.0) / tot))
        out.extend(np.random.choice(c, per, replace=len(c) < per).tolist())
    random.shuffle(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", default="ViT-B-16")
    ap.add_argument("--pretrained", default="openai")
    ap.add_argument("--sources", nargs="+", default=["ff", "dfdc", "fav"])
    ap.add_argument("--ff-train-dir", default=None, help="denser FF++ train crops, e.g. ../datasets/face_ff32/train")
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--samples", type=int, default=24000, help="balanced training crops drawn per epoch")
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-4, help="LayerNorm lr (head uses 10x)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--val-per-cell", type=int, default=2500, help="cap VAL crops per (source,label) to keep epochs fast")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "models" / "face_clip_ft.pt"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--reel-aug", action="store_true", help="add Reel-style filters/overlays/double compression (reel_aug)")
    ap.add_argument("--weights", nargs="*", default=[], help="per-source sampling weight, e.g. own=3 chan=2 (default 1 each)")
    ap.add_argument("--select-on", nargs="*", default=None, help="sources whose mean VAL AUC picks the best epoch (default: all)")
    ap.add_argument("--unfreeze-last", type=int, default=0, help="also train all weights of the last N transformer blocks")
    ap.add_argument("--block-lr", type=float, default=1e-5, help="lr for the unfrozen block weights")
    ap.add_argument("--skip-test", action="store_true", help="skip the slow all-source TEST report (use eval_reel_level.py)")
    ap.add_argument("--init", default=None, help="start from this checkpoint's LayerNorm+head weights (models/<file>)")
    args = ap.parse_args()
    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    backend_models_target = Path(__file__).resolve().parent.parent / "models" / out_path.name
    backend_models_target.parent.mkdir(parents=True, exist_ok=True)

    rows = collect(tuple(args.sources) + ("sdf",), ff_train_dir=args.ff_train_dir)
    paths = np.array([r[0] for r in rows]); y = np.array([r[1] for r in rows])
    vid = np.array([r[2] for r in rows]); src = np.array([r[3] for r in rows]); split = np.array([r[4] for r in rows])
    logger.info(f"{len(rows)} crops")

    tr_cells = {(s, l): np.where((split == "train") & (src == s) & (y == l))[0] for s in args.sources for l in (0, 1)}
    for k, v in tr_cells.items():
        logger.info(f"train cell {k}: {len(v)} crops")
    # VAL subset: whole videos, capped per cell (sorted by video so frames of a video stay together)
    va_idx = []
    for s in args.sources:
        for l in (0, 1):
            ids = np.where((split == "val") & (src == s) & (y == l))[0]
            if len(ids) > args.val_per_cell:
                vids_cell = sorted(set(vid[ids]))
                random.Random(0).shuffle(vids_cell)
                keep, n = set(), 0
                for v in vids_cell:
                    keep.add(v); n += int((vid[ids] == v).sum())
                    if n >= args.val_per_cell:
                        break
                ids = ids[np.isin(vid[ids], list(keep))]
            va_idx.extend(ids.tolist())
    va_idx = np.array(va_idx)
    logger.info(f"val crops: {len(va_idx)}")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = FaceCLIP(args.clip, args.pretrained, args.unfreeze_last).to(device)
    wts = {k: float(v) for k, v in (w.split("=") for w in args.weights)}
    if args.init:
        ck = torch.load(Path(__file__).resolve().parent.parent / "models" / args.init, map_location="cpu", weights_only=False)
        if ck["clip_model_name"] != args.clip:
            sys.exit(f"--init {args.init} is {ck['clip_model_name']}, not {args.clip}")
        model.load_state_dict(ck["ln_head_state"], strict=False)
        logger.info(f"initialised LayerNorms + head from {args.init}")
    if hasattr(model.visual, "set_grad_checkpointing"):
        model.visual.set_grad_checkpointing(True)
    blk_ids = {id(p) for p in model.block_params}
    ln_params = [p for p in model.visual.parameters() if p.requires_grad and id(p) not in blk_ids]
    n_train = sum(p.numel() for p in ln_params) + sum(p.numel() for p in model.block_params) + sum(p.numel() for p in model.head.parameters())
    logger.info(f"trainable: {n_train:,} params")
    groups = [{"params": ln_params, "lr": args.lr}, {"params": model.head.parameters(), "lr": args.lr * 10}]
    max_lrs = [args.lr, args.lr * 10]
    if model.block_params:
        groups.append({"params": model.block_params, "lr": args.block_lr}); max_lrs.append(args.block_lr)
    opt = torch.optim.AdamW(groups, weight_decay=1e-4)
    steps = args.epochs * (args.samples // args.batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=max_lrs, total_steps=steps, pct_start=0.1)
    scaler = torch.amp.GradScaler("cuda", enabled=device == "cuda")

    def val_score():
        p = predict(model, paths[va_idx].tolist(), device, args.batch * 2, args.workers)
        aucs, per = {}, {}
        for s in args.sources:
            m = src[va_idx] == s
            per[s] = video_level(vid[va_idx][m], y[va_idx][m], p[m])
            if len(set(per[s][0])) > 1:
                aucs[s] = roc_auc_score(*per[s])
        # real-only sources (e.g. "reels"): how well their real videos separate from every VAL fake video
        fakes = np.concatenate([vp[vy == 1] for vy, vp in per.values()] or [np.array([])])
        for s, (vy, vp) in per.items():
            if s not in aucs and len(vy) and (vy == 0).all() and len(fakes):
                aucs[s] = roc_auc_score(np.r_[np.zeros(len(vp)), np.ones(len(fakes))], np.r_[vp, fakes])
        sel = [v for k, v in aucs.items() if args.select_on is None or k in args.select_on]
        return float(np.mean(sel)), aucs, p

    best = (-1, None)
    for ep in range(1, args.epochs + 1):
        model.train()
        idx = balanced_epoch(tr_cells, args.samples, wts)
        dl = DataLoader(Crops(paths[idx].tolist(), y[idx], True, reel=args.reel_aug, srcs=src[idx]), batch_size=args.batch, shuffle=False,
                        num_workers=args.workers, drop_last=True, persistent_workers=False, pin_memory=True)
        tot, n = 0.0, 0
        for i, (x, t) in enumerate(dl):
            x, t = x.to(device, non_blocking=True), t.to(device, non_blocking=True)
            with torch.autocast("cuda", dtype=torch.float16, enabled=device == "cuda"):
                loss = F.binary_cross_entropy_with_logits(model(x), t)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.step(opt); scaler.update(); sched.step()
            tot += loss.item() * len(t); n += len(t)
            if i % 200 == 0:
                logger.info(f"  epoch {ep} step {i}/{len(dl)} loss {tot / max(n, 1):.4f}")
        score, aucs, _ = val_score()
        logger.info(f"epoch {ep}/{args.epochs} loss={tot / n:.4f} | val video AUC per source "
                    + ", ".join(f"{k}={v:.4f}" for k, v in aucs.items()) + f" | mean={score:.4f}")
        if score > best[0]:
            best = (score, {k: v.detach().cpu().clone() for k, v in model.trainable_state().items()})
            logger.info("  new best")
            payload = {
                "ln_head_state": best[1], "ff_train_dir": args.ff_train_dir,
                "clip_model_name": args.clip, "clip_pretrained": args.pretrained,
                "val_score": score, "val_auc": aucs, "sources": args.sources,
                "timestamp": datetime.now().isoformat()
            }
            torch.save(payload, out_path)
            if out_path != backend_models_target:
                torch.save(payload, backend_models_target)
            logger.info(f"  saved checkpoint to {out_path} and {backend_models_target}")

    model.load_state_dict(best[1], strict=False)
    _, aucs, pv = val_score()
    vy, vp = video_level(vid[va_idx], y[va_idx], pv)
    fpr, tpr, thr = roc_curve(vy, vp)
    thr5 = float(min(thr[np.where(fpr <= 0.05)[0][-1]], 0.999))
    logger.info(f"best mean val AUC {best[0]:.4f}; threshold at 5% FPR on VAL videos = {thr5:.3f}")

    metrics = {"val_auc": aucs}
    te = split == "test"
    if not args.skip_test:
        p_te = predict(model, paths[te].tolist(), device, args.batch * 2, args.workers)
        for s in args.sources + ["sdf"]:
            m = src[te] == s
            if m.any():
                metrics[s] = summarize(f"TEST {s}", vid[te][m], y[te][m], p_te[m], thr5)
        m = src[te] != "sdf"
        metrics["all_test"] = summarize("TEST all", vid[te][m], y[te][m], p_te[m], thr5)

    final_payload = {
        "ln_head_state": best[1], "ff_train_dir": args.ff_train_dir,
        "clip_model_name": args.clip, "clip_pretrained": args.pretrained,
        "thr": thr5, "metrics": metrics, "sources": args.sources,
        "timestamp": datetime.now().isoformat()
    }
    torch.save(final_payload, out_path)
    if out_path != backend_models_target:
        torch.save(final_payload, backend_models_target)
    logger.info(f"saved final model to {out_path} and {backend_models_target}")


if __name__ == "__main__":
    main()
