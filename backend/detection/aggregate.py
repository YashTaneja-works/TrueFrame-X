"""
aggregate.py — How per-frame face scores become one video score. Shared by the live video analyzer and
training/eval_face_suite.py so the evaluation measures exactly what production does.

    median  today's behaviour (robust to a few bad frames, blind to short fake segments)
    mean    uses every frame equally
    trim    mean after dropping the lowest and highest 20%
    top30   mean of the highest 30% of frames (sensitive to partial fakes, more false alarms on noisy real clips)
"""

from typing import Sequence

import numpy as np

MODES = ("median", "mean", "trim", "top30")


def aggregate(scores: Sequence[float], mode: str = "median") -> float:
    a = np.sort(np.asarray(scores, dtype=np.float64))
    if a.size == 0:
        raise ValueError("no scores to aggregate")
    if mode == "mean":
        return float(a.mean())
    if mode == "trim":
        k = int(a.size * 0.2)
        return float(a[k:a.size - k].mean()) if a.size - 2 * k > 0 else float(np.median(a))
    if mode == "top30":
        k = max(1, int(np.ceil(a.size * 0.3)))
        return float(a[-k:].mean())
    return float(np.median(a))
