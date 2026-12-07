"""Decision threshold selection helpers (`cdss.models.thresholds`, L4, §4).

Purpose:
    Computes Youden-J and risk-band mappings cleanly from validation probabilities and YAML config.
Why:
    Keeps operating threshold selection decoupled from test labels and aligned with `configs/global.yaml`.
"""

from typing import Tuple

import numpy as np
from sklearn.metrics import roc_curve

from cdss.config import get_global_config


def select_youden_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Compute optimal binary decision cutoff maximizing Youden's J statistic (`TPR - FPR`).

    Purpose:
        Selects clinically balanced screening threshold strictly on out-of-fold / validation predictions.
    Why:
        Supports threshold-aware decision support instead of assuming a default `0.50` cutoff (L4).

    Args:
        y_true: Binary labels `{0, 1}`.
        y_prob: Predicted positive-class probabilities in `[0, 1]`.

    Returns:
        Threshold float clipped into `(0.0, 1.0)`.

    Raises:
        ValueError: If `y_true` contains fewer than two unique classes.

    Example:
        >>> thr = select_youden_threshold(np.array([0, 0, 1, 1]), np.array([0.1, 0.2, 0.8, 0.9]))
    """
    if len(np.unique(y_true)) < 2:
        raise ValueError("Need both positive and negative classes to select Youden threshold.")
    fpr, tpr, thresholds = roc_curve(y_true, y_prob)
    j_scores = tpr - fpr
    best_idx = int(np.argmax(j_scores))
    thr = float(thresholds[best_idx])
    return round(min(max(thr, 0.01), 0.99), 4)


def assign_risk_band(prob: float) -> Tuple[str, str]:
    """Assign risk band key and label from `configs/global.yaml` thresholds (`low`, `moderate`, `high`, `critical`).

    Purpose:
        Maps continuous probability onto standardized risk tiers defined in `configs/global.yaml`.
    Why:
        Removes hard-coded UI/backend probability tier thresholds (§5).

    Args:
        prob: Probability in `[0.0, 1.0]` (or percentage `[0, 100]` auto-scaled).

    Returns:
        Tuple `(band_key, band_description)`.

    Raises:
        None.

    Example:
        >>> assign_risk_band(0.75)
        ('critical', 'Critical Risk (>= 0.70)')
    """
    p = prob / 100.0 if prob > 1.0 else prob
    bands = get_global_config()["risk_bands"]
    if p >= float(bands["high_max"]):
        return "critical", f"Critical Risk (>= {bands['high_max']:.2f})"
    if p >= float(bands["moderate_max"]):
        return "high", f"High Risk (>= {bands['moderate_max']:.2f})"
    if p >= float(bands["low_max"]):
        return "moderate", f"Moderate Risk (>= {bands['low_max']:.2f})"
    return "low", f"Low Risk (< {bands['low_max']:.2f})"
