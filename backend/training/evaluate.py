"""
evaluate.py — Comprehensive model evaluation on Celeb-DF v2 test set.

Computes:
  - Accuracy, Precision, Recall, F1-Score
  - AUC-ROC, AUC-PR
  - Confusion Matrix
  - Per-threshold analysis
  - Inference latency statistics
  - Saves all results to JSON + plots

Run:
  cd backend
  python training/evaluate.py

Outputs:
  backend/models/evaluation_results.json
  backend/models/confusion_matrix.png
  backend/models/roc_curve.png
"""

import sys
import json
import time
from pathlib import Path

import torch
import numpy as np
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for headless environments
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, roc_curve, precision_recall_curve, confusion_matrix,
    average_precision_score, classification_report,
)
from torch.utils.data import DataLoader
from loguru import logger
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings
from detection.deepfake_model import EfficientNetDeepfakeClassifier
from training.dataset import CelebDFDataset, FrameExtractor, get_val_transforms


# ── Evaluation Config ─────────────────────────────────────────────────────────
DATASET_PATH = Path(settings.DATASET_PATH)
CACHE_DIR = DATASET_PATH.parent / "celeb_df_faces_cache"
MODEL_PATH = Path(settings.MODEL_PATH)
OUTPUT_DIR = MODEL_PATH.parent
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_model(device: torch.device) -> EfficientNetDeepfakeClassifier:
    model = EfficientNetDeepfakeClassifier(pretrained=False)
    if MODEL_PATH.exists():
        checkpoint = torch.load(MODEL_PATH, map_location=device, weights_only=True)
        state_dict = checkpoint.get("model_state_dict", checkpoint)
        model.load_state_dict(state_dict)
        logger.info(f"Model loaded from {MODEL_PATH}")
    else:
        logger.error(f"No model found at {MODEL_PATH}. Run training first.")
        sys.exit(1)
    return model.to(device).eval()


def run_inference(
    model: EfficientNetDeepfakeClassifier,
    dataloader: DataLoader,
    device: torch.device,
) -> tuple[np.ndarray, np.ndarray, list[float]]:
    """
    Run inference on test set.
    Returns (true_labels, pred_probs, latencies_ms).
    """
    all_labels, all_probs, latencies = [], [], []

    with torch.no_grad():
        for images, labels in tqdm(dataloader, desc="Evaluating"):
            images = images.to(device)
            t0 = time.perf_counter()

            if device.type == "cuda":
                with torch.amp.autocast("cuda"):
                    probs = model.predict_proba(images)
            else:
                probs = model.predict_proba(images)

            elapsed_ms = (time.perf_counter() - t0) * 1000 / len(images)
            latencies.append(elapsed_ms)

            all_probs.extend(probs.cpu().numpy().tolist())
            all_labels.extend(labels.numpy().tolist())

    return np.array(all_labels), np.array(all_probs), latencies


def plot_confusion_matrix(cm: np.ndarray, output_path: Path):
    plt.figure(figsize=(8, 6))
    sns.set_style("darkgrid")
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=["REAL", "DEEPFAKE"],
        yticklabels=["REAL", "DEEPFAKE"],
        cbar=True,
    )
    plt.title("Confusion Matrix — Celeb-DF v2 Test Set", fontsize=14, fontweight="bold")
    plt.ylabel("True Label", fontsize=12)
    plt.xlabel("Predicted Label", fontsize=12)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    logger.info(f"Confusion matrix saved: {output_path}")


def plot_roc_curve(labels: np.ndarray, probs: np.ndarray, auc: float, output_path: Path):
    fpr, tpr, _ = roc_curve(labels, probs)
    plt.figure(figsize=(8, 6))
    plt.plot(fpr, tpr, color="#4F46E5", linewidth=2, label=f"ROC Curve (AUC = {auc:.4f})")
    plt.plot([0, 1], [0, 1], "k--", linewidth=1, alpha=0.7, label="Random Classifier")
    plt.fill_between(fpr, tpr, alpha=0.1, color="#4F46E5")
    plt.xlabel("False Positive Rate", fontsize=12)
    plt.ylabel("True Positive Rate", fontsize=12)
    plt.title("ROC Curve — DeepGuard EfficientNet-B4", fontsize=14, fontweight="bold")
    plt.legend(loc="lower right")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    logger.info(f"ROC curve saved: {output_path}")


def plot_precision_recall_curve(labels: np.ndarray, probs: np.ndarray, ap: float, output_path: Path):
    precision, recall, _ = precision_recall_curve(labels, probs)
    plt.figure(figsize=(8, 6))
    plt.plot(recall, precision, color="#10B981", linewidth=2, label=f"PR Curve (AP = {ap:.4f})")
    plt.fill_between(recall, precision, alpha=0.1, color="#10B981")
    plt.xlabel("Recall", fontsize=12)
    plt.ylabel("Precision", fontsize=12)
    plt.title("Precision-Recall Curve — DeepGuard", fontsize=14, fontweight="bold")
    plt.legend(loc="upper right")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    logger.info(f"PR curve saved: {output_path}")


def evaluate():
    logger.info("=" * 60)
    logger.info("  DeepGuard — Model Evaluation on Celeb-DF v2 Test Set")
    logger.info("=" * 60)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")

    # ── Load model ────────────────────────────────────────────────────
    model = load_model(device)

    # ── Load test dataset ─────────────────────────────────────────────
    extractor = FrameExtractor(DATASET_PATH, CACHE_DIR)
    manifest = extractor.process_dataset()

    test_dataset = CelebDFDataset(
        manifest, split="test",
        transform=get_val_transforms(settings.MODEL_INPUT_SIZE),
        test_video_list=DATASET_PATH / "List_of_testing_videos.txt",
    )
    test_loader = DataLoader(
        test_dataset,
        batch_size=32,
        shuffle=False,
        num_workers=settings.NUM_WORKERS,
    )
    logger.info(f"Test set: {len(test_dataset)} samples")

    # ── Run inference ─────────────────────────────────────────────────
    labels, probs, latencies = run_inference(model, test_loader, device)
    preds = (probs >= settings.DETECTION_THRESHOLD).astype(int)

    # ── Compute metrics ───────────────────────────────────────────────
    acc = accuracy_score(labels, preds)
    prec = precision_score(labels, preds, zero_division=0)
    rec = recall_score(labels, preds, zero_division=0)
    f1 = f1_score(labels, preds, zero_division=0)
    auc = roc_auc_score(labels, probs) if len(np.unique(labels)) > 1 else 0.0
    ap = average_precision_score(labels, probs)
    cm = confusion_matrix(labels, preds)
    tn, fp, fn, tp = cm.ravel()

    avg_lat = np.mean(latencies)
    p95_lat = np.percentile(latencies, 95)
    throughput = 1000.0 / avg_lat  # frames per second

    logger.info("\n" + "="*50)
    logger.info("  EVALUATION RESULTS")
    logger.info("="*50)
    logger.info(f"  Accuracy:          {acc:.4f} ({acc*100:.2f}%)")
    logger.info(f"  Precision:         {prec:.4f}")
    logger.info(f"  Recall:            {rec:.4f}")
    logger.info(f"  F1-Score:          {f1:.4f}")
    logger.info(f"  AUC-ROC:           {auc:.4f}")
    logger.info(f"  Avg Precision:     {ap:.4f}")
    logger.info(f"  ---")
    logger.info(f"  TP: {tp}  TN: {tn}  FP: {fp}  FN: {fn}")
    logger.info(f"  ---")
    logger.info(f"  Avg Latency:       {avg_lat:.2f} ms/frame")
    logger.info(f"  P95 Latency:       {p95_lat:.2f} ms/frame")
    logger.info(f"  Throughput:        {throughput:.1f} FPS")
    logger.info("="*50)
    logger.info("\n" + classification_report(labels, preds, target_names=["REAL", "DEEPFAKE"]))

    # ── Save results JSON ─────────────────────────────────────────────
    results = {
        "model": settings.MODEL_NAME,
        "dataset": "Celeb-DF-v2",
        "test_samples": len(labels),
        "threshold": settings.DETECTION_THRESHOLD,
        "metrics": {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "auc_roc": round(auc, 4),
            "average_precision": round(ap, 4),
        },
        "confusion_matrix": {
            "true_positive": int(tp),
            "true_negative": int(tn),
            "false_positive": int(fp),
            "false_negative": int(fn),
        },
        "latency": {
            "avg_ms": round(avg_lat, 2),
            "p95_ms": round(p95_lat, 2),
            "throughput_fps": round(throughput, 1),
        },
        "device": str(device),
    }

    results_path = OUTPUT_DIR / "evaluation_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    logger.info(f"Results saved: {results_path}")

    # ── Generate plots ────────────────────────────────────────────────
    plot_confusion_matrix(cm, OUTPUT_DIR / "confusion_matrix.png")
    plot_roc_curve(labels, probs, auc, OUTPUT_DIR / "roc_curve.png")
    plot_precision_recall_curve(labels, probs, ap, OUTPUT_DIR / "pr_curve.png")

    logger.info("\n✅ Evaluation complete!")
    return results


if __name__ == "__main__":
    evaluate()
