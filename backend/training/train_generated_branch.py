"""
train_generated_branch.py — Train universal AI-generated face branch.

Uses frozen open_clip ViT-B-16 visual encoder + regularized Logistic Regression probe
with compression and scale augmentation (JPEG q50-95, down-up scaling, sensor blur).

Reference:
  - TrueFrame-X Final Causes & Fixes Plan (Appendix A Snippet 4 & Snippet 7)
  - Ojha et al., 'Towards Universal Fake Image Detectors', CVPR 2023
  - Cozzolino et al., 'Raising the Bar of AI-generated Image Detection with CLIP', CVPRW 2024
"""

import os
import io
import sys
import random
import joblib
import numpy as np
import pandas as pd
import torch
import open_clip
from PIL import Image, ImageFilter
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, accuracy_score, classification_report
from huggingface_hub import hf_hub_download
from loguru import logger

# Augmentations for video-compression & screen-capture invariance (Snippet 7)
def apply_augmentations(img: Image.Image) -> Image.Image:
    """Randomly apply JPEG compression, resize/downsample, and mild blur."""
    p = random.random()
    if p < 0.60:
        # Random JPEG compression
        q = random.randint(50, 95)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q)
        buf.seek(0)
        img = Image.open(buf).convert("RGB")

    if random.random() < 0.40:
        # Downscale and upscale back (replicates video viewport downsampling)
        scale = random.uniform(0.50, 0.85)
        w, h = img.size
        nw, nh = max(32, int(w * scale)), max(32, int(h * scale))
        img = img.resize((nw, nh), Image.BILINEAR).resize((w, h), Image.BILINEAR)

    if random.random() < 0.25:
        # Mild sensor blur / motion jitter
        img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.4, 1.2)))

    return img


def load_dataset_split(repo_id: str, split_filename: str):
    logger.info(f"Downloading/loading {split_filename} from {repo_id}...")
    parquet_path = hf_hub_download(repo_id=repo_id, filename=split_filename, repo_type="dataset")
    df = pd.read_parquet(parquet_path)
    logger.info(f"Loaded {len(df)} samples from {split_filename}.")
    return df


def extract_features(df: pd.DataFrame, model, preprocess, device, augment: bool = False, max_samples: int = 2500):
    if len(df) > max_samples:
        df = df.sample(n=max_samples, random_state=42).reset_index(drop=True)

    embeddings = []
    labels = []

    batch_imgs = []
    batch_labels = []
    batch_size = 64

    logger.info(f"Extracting CLIP ViT-B-16 features for {len(df)} samples (augment={augment})...")

    with torch.no_grad():
        for idx, row in df.iterrows():
            img_dict = row["image"]
            raw_bytes = img_dict["bytes"]
            img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")

            if augment:
                img = apply_augmentations(img)

            # In desireemcv/face-real-vs-fake: '0' is FAKE, '1' is REAL
            # Our detection target: 1 = AI-GENERATED (FAKE), 0 = REAL
            label_val = 1 if row["label"] == 0 else 0

            tensor = preprocess(img)
            batch_imgs.append(tensor)
            batch_labels.append(label_val)

            if len(batch_imgs) == batch_size or idx == len(df) - 1:
                batch_tensor = torch.stack(batch_imgs).to(device)
                feats = model.encode_image(batch_tensor)
                feats = feats / feats.norm(dim=-1, keepdim=True)
                embeddings.append(feats.cpu().numpy())
                labels.extend(batch_labels)
                batch_imgs = []
                batch_labels = []

    X = np.concatenate(embeddings, axis=0)
    y = np.array(labels, dtype=np.int32)
    return X, y


def main():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"Using device: {device}")

    # Load frozen open_clip ViT-B-16
    logger.info("Loading open_clip ViT-B-16 (openai pretrained)...")
    clip_model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-16", pretrained="openai")
    clip_model = clip_model.eval().to(device)

    # 1. Load Train & Validation Splits
    repo_id = "desireemcv/face-real-vs-fake"
    train_df = load_dataset_split(repo_id, "data/train-00000-of-00001.parquet")
    val_df = load_dataset_split(repo_id, "data/validation-00000-of-00001.parquet")

    # 2. Extract Features
    X_train, y_train = extract_features(train_df, clip_model, preprocess, device, augment=True, max_samples=2500)
    X_val, y_val = extract_features(val_df, clip_model, preprocess, device, augment=False, max_samples=800)

    logger.info(f"X_train shape: {X_train.shape}, positive (fake) ratio: {y_train.mean():.3f}")
    logger.info(f"X_val shape: {X_val.shape}, positive (fake) ratio: {y_val.mean():.3f}")

    # 3. Train Regularized Logistic Regression Probe
    logger.info("Training Logistic Regression classifier (C=1.0, L2, balanced)...")
    clf = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced", random_state=42)
    clf.fit(X_train, y_train)

    # 4. Evaluate on Validation Set
    val_probs = clf.predict_proba(X_val)[:, 1]
    val_preds = (val_probs >= 0.50).astype(int)

    val_acc = accuracy_score(y_val, val_preds)
    val_auc = roc_auc_score(y_val, val_probs)

    logger.info(f"Validation Accuracy: {val_acc * 100:.2f}%")
    logger.info(f"Validation AUC-ROC:  {val_auc:.4f}")
    logger.info("\n" + classification_report(y_val, val_preds, target_names=["REAL", "AI-GENERATED"]))

    # 5. Save the trained probe
    os.makedirs("backend/models", exist_ok=True)
    out_path = "backend/models/generated_branch_v1.joblib"
    joblib.dump({
        "model": clf,
        "clip_model_name": "ViT-B-16",
        "clip_pretrained": "openai",
        "val_acc": val_acc,
        "val_auc": val_auc,
    }, out_path)
    logger.info(f"Generated branch probe saved successfully to {out_path} ✓")


if __name__ == "__main__":
    main()
