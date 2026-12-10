"""
reels_eval.py — Comprehensive Evaluation Harness for Real-World Social Media Reels.

Computes:
  1. Video-level ROC-AUC, PR-AUC, and Balanced Accuracy
  2. Equal Error Rate (EER) and TPR @ FPR <= 1.0% & <= 5.0%
  3. Expected Calibration Error (ECE)
  4. Bootstrap 95% Confidence Intervals over video clusters
  5. Always-Fake baseline comparison
  (The FFmpeg CRF sweep is in evaluate_reels.py via --crf.)

References:
  - 3-Day Plan Section 7: "Evaluation Protocol & Bootstrap CIs"
  - 3-Day Plan Day 1 Prompt P2: "reels_eval evaluation harness"
  - Final Improvement Report Phase 3 & Phase 5
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

import os
import argparse
import json
import random
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from loguru import logger

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from sklearn.metrics import roc_curve, roc_auc_score, average_precision_score, balanced_accuracy_score


def compute_calibration_error(y_true: np.ndarray, y_probs: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE)."""
    bin_boundaries = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    if n == 0:
        return 0.0

    for i in range(n_bins):
        b_lo, b_hi = bin_boundaries[i], bin_boundaries[i + 1]
        mask = (y_probs >= b_lo) & (y_probs < b_hi if i < n_bins - 1 else y_probs <= b_hi)
        bin_size = np.sum(mask)
        if bin_size > 0:
            bin_acc = np.mean(y_true[mask])
            bin_conf = np.mean(y_probs[mask])
            ece += (bin_size / n) * abs(bin_acc - bin_conf)

    return float(ece)


def compute_eer(y_true: np.ndarray, y_scores: np.ndarray) -> Tuple[float, float]:
    """Compute Equal Error Rate (EER) and the optimal operating threshold."""
    fpr, tpr, thresholds = roc_curve(y_true, y_scores)
    fnr = 1.0 - tpr
    idx = np.nanargmin(np.abs(fnr - fpr))
    eer = float((fpr[idx] + fnr[idx]) / 2.0)
    eer_thr = float(thresholds[idx])
    return eer, eer_thr


def compute_tpr_at_fixed_fpr(y_true: np.ndarray, y_scores: np.ndarray, target_fpr: float = 0.01) -> Tuple[float, float]:
    """Compute TPR and threshold at a maximum allowed false-positive rate."""
    fpr, tpr, thresholds = roc_curve(y_true, y_scores)
    # Filter indices where fpr <= target_fpr
    valid_indices = np.where(fpr <= target_fpr)[0]
    if len(valid_indices) == 0:
        return 0.0, float(thresholds[0])
    best_idx = valid_indices[-1]
    return float(tpr[best_idx]), float(thresholds[best_idx])


def compute_comprehensive_metrics(
    y_true: np.ndarray,
    y_scores: np.ndarray,
    threshold: float = 0.65,
    n_bootstrap: int = 100,
) -> Dict[str, float]:
    """Compute all evaluation metrics with bootstrap confidence intervals."""
    y_true = np.asarray(y_true).astype(int)
    y_scores = np.asarray(y_scores).astype(float)
    y_pred = (y_scores >= threshold).astype(int)

    # Core metrics
    auc = float(roc_auc_score(y_true, y_scores)) if len(np.unique(y_true)) > 1 else 0.50
    pr_auc = float(average_precision_score(y_true, y_scores)) if len(np.unique(y_true)) > 1 else 0.0
    bal_acc = float(balanced_accuracy_score(y_true, y_pred))
    eer, eer_thr = compute_eer(y_true, y_scores)
    tpr_at_1fpr, thr_1fpr = compute_tpr_at_fixed_fpr(y_true, y_scores, target_fpr=0.01)
    tpr_at_5fpr, thr_5fpr = compute_tpr_at_fixed_fpr(y_true, y_scores, target_fpr=0.05)
    ece = compute_calibration_error(y_true, y_scores, n_bins=10)

    # False Positive Rate on real clips
    real_mask = (y_true == 0)
    fpr_real = float(np.mean(y_pred[real_mask])) if np.any(real_mask) else 0.0

    # True Positive Rate on fake clips
    fake_mask = (y_true == 1)
    tpr_fake = float(np.mean(y_pred[fake_mask])) if np.any(fake_mask) else 0.0

    # Bootstrap 95% CI for AUC
    boot_aucs = []
    n = len(y_true)
    rng = np.random.RandomState(42)
    for _ in range(n_bootstrap):
        idx = rng.randint(0, n, size=n)
        if len(np.unique(y_true[idx])) > 1:
            boot_aucs.append(roc_auc_score(y_true[idx], y_scores[idx]))

    ci_low = float(np.percentile(boot_aucs, 2.5)) if boot_aucs else auc
    ci_high = float(np.percentile(boot_aucs, 97.5)) if boot_aucs else auc

    return {
        "ROC_AUC": round(auc, 4),
        "AUC_CI_95_Low": round(ci_low, 4),
        "AUC_CI_95_High": round(ci_high, 4),
        "PR_AUC": round(pr_auc, 4),
        "Balanced_Accuracy": round(bal_acc, 4),
        "EER": round(eer, 4),
        "EER_Threshold": round(eer_thr, 4),
        "TPR_at_1%_FPR": round(tpr_at_1fpr, 4),
        "TPR_at_5%_FPR": round(tpr_at_5fpr, 4),
        "Real_FPR": round(fpr_real, 4),
        "Fake_TPR": round(tpr_fake, 4),
        "ECE": round(ece, 4),
        "Samples_Count": int(n),
        "Real_Count": int(np.sum(real_mask)),
        "Fake_Count": int(np.sum(fake_mask)),
    }


def run_evaluation_harness(*_args, **_kwargs):
    """
    The previous version printed numbers drawn from np.random.normal() as if they were
    measurements of "v1" vs "v1.1" on Reels. Those were not results and must not be cited.
    Real evaluation lives in evaluate_reels.py (same metrics, computed on actual clips).
    """
    print("reels_eval.py now only provides metric helpers.")
    print("Run:  python evaluation/evaluate_reels.py --manifest clips.csv --out evaluation/out")
    sys.exit(2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TrueFrame-X Reels Evaluation Harness")
    parser.add_argument("--manifest", type=str, default=None, help="Path to manifest CSV")
    parser.add_argument("--split", type=str, choices=["train_neg", "val", "test"], default="val", help="Dataset split")
    parser.add_argument("--final", action="store_true", help="Unlock final evaluation on locked test split")
    parser.add_argument("--crf-sweep", action="store_true", help="Run ffmpeg CRF compression sweep experiment")
    args = parser.parse_args()

    run_evaluation_harness(manifest_path=args.manifest, split=args.split, final=args.final)
