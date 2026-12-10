"""
train.py — Fine-tuning EfficientNet-B4 on Celeb-DF v2 dataset.

Training setup:
  - Backbone: EfficientNet-B4 (ImageNet pretrained via timm)
  - Optimizer: AdamW with cosine LR schedule
  - Loss: Binary Cross-Entropy
  - Mixed Precision: torch.amp (FP16) for RTX 3050
  - Early stopping: patience=5
  - Checkpointing: saves best val-accuracy model

Run:
  cd backend
  python training/train.py

Estimated training time on RTX 3050 4GB: ~2-4 hours
"""

import os
import sys
import json
import time
import argparse
import warnings
from pathlib import Path
from datetime import datetime

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torch.optim.lr_scheduler import CosineAnnealingLR
import numpy as np
from loguru import logger
from tqdm import tqdm
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix,
)

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings
from detection.deepfake_model import EfficientNetDeepfakeClassifier
from training.dataset import CelebDFDataset, FrameExtractor, get_train_transforms, get_val_transforms

warnings.filterwarnings("ignore")


# ── Training Config ────────────────────────────────────────────────────────────

class TrainConfig:
    DATASET_PATH = Path(settings.DATASET_PATH)
    CACHE_DIR = Path(settings.DATASET_PATH).parent / "celeb_df_faces_cache"
    MODEL_SAVE_PATH = Path(settings.MODEL_PATH)
    MODEL_SAVE_PATH.parent.mkdir(parents=True, exist_ok=True)

    BATCH_SIZE = settings.TRAIN_BATCH_SIZE       # 8 (safe for 4GB VRAM)
    EPOCHS = settings.TRAIN_EPOCHS               # 20
    LR = settings.LEARNING_RATE                  # 1e-4
    WEIGHT_DECAY = settings.WEIGHT_DECAY         # 1e-4
    USE_AMP = settings.USE_AMP                   # True (FP16)
    PATIENCE = settings.EARLY_STOPPING_PATIENCE  # 5
    NUM_WORKERS = 0                              # Must be 0 on Windows (no fork support)
    IMAGE_SIZE = settings.MODEL_INPUT_SIZE       # 224
    FRAMES_PER_VIDEO = settings.FRAMES_PER_VIDEO # 30


cfg = TrainConfig()


# ── Helper Functions ───────────────────────────────────────────────────────────

def compute_class_weights(dataset: CelebDFDataset) -> torch.Tensor:
    """Compute class weights to handle class imbalance."""
    labels = [s[1] for s in dataset.samples]
    n_real = labels.count(0)
    n_fake = labels.count(1)
    total = n_real + n_fake
    weight_real = total / (2 * n_real) if n_real > 0 else 1.0
    weight_fake = total / (2 * n_fake) if n_fake > 0 else 1.0
    logger.info(f"Class weights → Real: {weight_real:.3f}, Fake: {weight_fake:.3f}")
    return torch.tensor([weight_real, weight_fake])


def save_checkpoint(model, optimizer, epoch, val_accuracy, val_loss, path):
    torch.save({
        "model_state_dict": model.state_dict(),
        "optimizer_state_dict": optimizer.state_dict(),
        "epoch": epoch,
        "val_accuracy": val_accuracy,
        "val_loss": val_loss,
        "timestamp": datetime.now().isoformat(),
    }, path)
    logger.info(f"Checkpoint saved: epoch={epoch}, val_acc={val_accuracy:.4f}")


# ── Training Loop ──────────────────────────────────────────────────────────────

def train_epoch(
    model, dataloader, optimizer, criterion, scaler, device
) -> tuple[float, float]:
    """Single training epoch. Returns (avg_loss, accuracy)."""
    model.train()
    total_loss = 0.0
    all_preds, all_labels = [], []

    pbar = tqdm(dataloader, desc="  Train", leave=False)
    for images, labels in pbar:
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True).unsqueeze(1)

        optimizer.zero_grad()

        if cfg.USE_AMP and device.type == "cuda":
            with torch.amp.autocast("cuda"):
                outputs = model(images)
                loss = criterion(outputs, labels)
            scaler.scale(loss).backward()
            # Unscale BEFORE gradient clipping (required for AMP)
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            scaler.step(optimizer)
            scaler.update()
        else:
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            # Gradient clipping prevents NaN from exploding gradients
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()

        # Skip NaN batches (can happen early in training with AMP)
        if torch.isnan(loss):
            logger.warning("NaN loss detected — skipping batch")
            continue

        total_loss += loss.item()
        # Threshold at 0.0 because outputs are raw logits (not probabilities)
        preds = (outputs.detach().squeeze(1) >= 0.0).float().cpu().numpy()
        all_preds.extend(preds.tolist())
        all_labels.extend(labels.squeeze(1).cpu().numpy().tolist())
        pbar.set_postfix(loss=f"{loss.item():.4f}")

    avg_loss = total_loss / max(len(dataloader), 1)
    accuracy = accuracy_score(all_labels, all_preds) if all_labels else 0.0
    return avg_loss, accuracy


@torch.no_grad()
def validate(model, dataloader, criterion, device) -> tuple[float, float, np.ndarray, np.ndarray]:
    """Validation pass. Returns (loss, accuracy, labels, logits)."""
    model.eval()
    total_loss = 0.0
    all_preds, all_probs, all_labels = [], [], []

    for images, labels in tqdm(dataloader, desc="  Valid", leave=False):
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True).unsqueeze(1)

        if cfg.USE_AMP and device.type == "cuda":
            with torch.amp.autocast("cuda"):
                outputs = model(images)
                loss = criterion(outputs, labels)
        else:
            outputs = model(images)
            loss = criterion(outputs, labels)

        if torch.isnan(loss):
            continue

        total_loss += loss.item()
        # outputs are raw logits — threshold at 0.0
        logits = outputs.squeeze(1).cpu().float()   # cast to fp32 from fp16
        probs = logits.numpy()
        preds = (probs >= 0.0).astype(float)
        all_probs.extend(probs.tolist())
        all_preds.extend(preds.tolist())
        all_labels.extend(labels.squeeze(1).cpu().numpy().tolist())

    avg_loss = total_loss / max(len(dataloader), 1)
    accuracy = accuracy_score(all_labels, all_preds) if all_labels else 0.0
    return avg_loss, accuracy, np.array(all_labels), np.array(all_probs)


# ── Main Training Function ─────────────────────────────────────────────────────

def train():
    logger.info("=" * 60)
    logger.info("  DeepGuard — EfficientNet-B4 Fine-Tuning on Celeb-DF v2")
    logger.info("=" * 60)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")
    if device.type == "cuda":
        logger.info(f"GPU: {torch.cuda.get_device_name(0)}")
        logger.info(f"VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")

    # ── 1. Prepare Dataset ────────────────────────────────────────────
    if not cfg.DATASET_PATH.exists():
        logger.error(
            f"Dataset not found at {cfg.DATASET_PATH}. "
            "Run: python training/download_dataset.py"
        )
        sys.exit(1)

    extractor = FrameExtractor(
        dataset_path=cfg.DATASET_PATH,
        cache_dir=cfg.CACHE_DIR,
        frames_per_video=cfg.FRAMES_PER_VIDEO,
        face_size=cfg.IMAGE_SIZE,
    )
    manifest = extractor.process_dataset()

    test_list = cfg.DATASET_PATH / "List_of_testing_videos.txt"

    train_dataset = CelebDFDataset(
        manifest, split="train",
        transform=get_train_transforms(cfg.IMAGE_SIZE),
        test_video_list=test_list,
    )
    val_dataset = CelebDFDataset(
        manifest, split="val",
        transform=get_val_transforms(cfg.IMAGE_SIZE),
        test_video_list=test_list,
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=cfg.BATCH_SIZE,
        shuffle=True,
        num_workers=0,          # Must be 0 on Windows
        pin_memory=False,       # Disabled: incompatible with num_workers=0 + CUDA
        persistent_workers=False,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=cfg.BATCH_SIZE * 2,
        shuffle=False,
        num_workers=0,          # Must be 0 on Windows
        pin_memory=False,
        persistent_workers=False,
    )

    # ── 2. Model Setup ────────────────────────────────────────────────
    model = EfficientNetDeepfakeClassifier(pretrained=True).to(device)
    logger.info(f"Model parameters: {sum(p.numel() for p in model.parameters()):,}")

    # Loss: BCELoss (model outputs sigmoid probabilities)
    class_weights = compute_class_weights(train_dataset)
    pos_weight = torch.tensor([class_weights[1] / class_weights[0]]).to(device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)

    # Wrap model output for BCEWithLogitsLoss (needs raw logits)
    # Re-define model without final sigmoid for training
    model.classifier[-1] = nn.Identity()   # Remove sigmoid for BCEWithLogitsLoss

    optimizer = optim.AdamW(
        model.parameters(),
        lr=cfg.LR,
        weight_decay=cfg.WEIGHT_DECAY,
    )
    scheduler = CosineAnnealingLR(optimizer, T_max=cfg.EPOCHS, eta_min=1e-6)
    scaler = torch.amp.GradScaler("cuda") if (cfg.USE_AMP and device.type == "cuda") else None

    # ── 3. Training Loop ──────────────────────────────────────────────
    best_val_acc = 0.0
    patience_counter = 0
    history = []

    for epoch in range(1, cfg.EPOCHS + 1):
        logger.info(f"\nEpoch {epoch}/{cfg.EPOCHS} (LR={scheduler.get_last_lr()[0]:.2e})")
        t0 = time.time()

        train_loss, train_acc = train_epoch(
            model, train_loader, optimizer, criterion, scaler, device
        )
        val_loss, val_acc, val_labels, val_probs = validate(
            model, val_loader, criterion, device
        )
        scheduler.step()

        epoch_time = time.time() - t0

        # Apply sigmoid to convert logits → probabilities
        val_probs_sigmoid = torch.sigmoid(torch.tensor(val_probs, dtype=torch.float32)).numpy()

        # NaN-safe AUC and F1 — replace any remaining NaN with 0.5 (uncertain)
        nan_mask = np.isnan(val_probs_sigmoid)
        if nan_mask.any():
            logger.warning(f"  {nan_mask.sum()} NaN predictions replaced with 0.5")
            val_probs_sigmoid = np.where(nan_mask, 0.5, val_probs_sigmoid)

        val_preds = (val_probs_sigmoid >= 0.5).astype(int)
        auc = roc_auc_score(val_labels, val_probs_sigmoid) if len(np.unique(val_labels)) > 1 else 0.0
        f1 = f1_score(val_labels, val_preds, zero_division=0)

        logger.info(
            f"  Train: loss={train_loss:.4f}, acc={train_acc:.4f} | "
            f"Val: loss={val_loss:.4f}, acc={val_acc:.4f}, "
            f"f1={f1:.4f}, auc={auc:.4f} | "
            f"Time: {epoch_time:.1f}s"
        )

        record = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "train_acc": round(train_acc, 4),
            "val_loss": round(val_loss, 4),
            "val_acc": round(val_acc, 4),
            "val_f1": round(f1, 4),
            "val_auc": round(auc, 4),
        }
        history.append(record)

        # Save best model (re-add sigmoid for inference compatibility)
        model.classifier[-1] = nn.Sigmoid()
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            patience_counter = 0
            save_checkpoint(model, optimizer, epoch, val_acc, val_loss, cfg.MODEL_SAVE_PATH)
            logger.info(f"  ✓ New best model saved (val_acc={best_val_acc:.4f})")
        else:
            patience_counter += 1
            if patience_counter >= cfg.PATIENCE:
                logger.info(f"  Early stopping after {epoch} epochs.")
                break
        # Remove sigmoid again for next training epoch
        model.classifier[-1] = nn.Identity()

    # ── 4. Save Training History ──────────────────────────────────────
    history_path = cfg.MODEL_SAVE_PATH.parent / "training_history.json"
    with open(history_path, "w") as f:
        json.dump(history, f, indent=2)
    logger.info(f"Training history saved to {history_path}")
    logger.info(f"\n✅ Training complete! Best val accuracy: {best_val_acc:.4f}")
    logger.info(f"   Model saved to: {cfg.MODEL_SAVE_PATH}")


if __name__ == "__main__":
    train()
