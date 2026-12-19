"""Comprehensive predictive discrimination, log-loss & operating-point metrics (`cdss.eval.metrics`, P6).

Purpose:
    Implements ROC-AUC, AUPRC (+ prevalence baseline), Brier, Log-Loss, Calibration Slope/Intercept,
    ECE, Sensitivity, Specificity, PPV, NPV, F2, and exact confusion counts tested on hand-computed cases.
"""

from typing import Any, Dict

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    log_loss,
    recall_score,
    roc_auc_score,
)

from cdss.models.thresholds import compute_threshold_confusion_metrics
from src.models.calibration_and_dca import (
    calibration_slope_intercept,
    expected_calibration_error,
    expected_calibration_error_equal_frequency,
)
from src.models.evaluate import evaluate_repeated_cv


def compute_binary_classification_metrics(
    y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5
) -> Dict[str, float]:
    """Compute core discrimination and probabilistic classification metrics cleanly."""
    if len(np.unique(y_true)) < 2:
        raise ValueError("Both classes required to compute ROC-AUC.")
    preds = (np.asarray(y_prob, dtype=float) >= threshold).astype(int)
    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "accuracy": round(float(accuracy_score(y_true, preds)), 4),
        "sensitivity_recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
    }


def compute_comprehensive_predictive_metrics(
    y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5, ece_bins: int = 10
) -> Dict[str, Any]:
    """Compute full P6 discrimination, calibration, and threshold confusion metrics."""
    y_arr = np.asarray(y_true, dtype=int)
    p_arr = np.clip(np.asarray(y_prob, dtype=float), 1e-6, 1.0 - 1e-6)
    if len(np.unique(y_arr)) < 2:
        raise ValueError("Both binary classes required to evaluate predictive metrics.")

    prevalence = float(np.mean(y_arr))
    roc = float(roc_auc_score(y_arr, p_arr))
    auprc = float(average_precision_score(y_arr, p_arr))
    ll = float(log_loss(y_arr, p_arr))
    brier = float(brier_score_loss(y_arr, p_arr))
    ece_eq_freq = expected_calibration_error_equal_frequency(y_arr, p_arr, n_bins=ece_bins)
    ece_eq_width = expected_calibration_error(y_arr, p_arr, n_bins=ece_bins, binning="equal_width")
    slope_int = calibration_slope_intercept(y_arr, p_arr)
    thr_metrics = compute_threshold_confusion_metrics(y_arr, p_arr, threshold=threshold, beta=2.0)

    preds = (p_arr >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_arr, preds, labels=[0, 1]).ravel()
    acc = float((tp + tn) / max(len(y_arr), 1))

    return {
        "n_samples": int(len(y_arr)),
        "prevalence": round(prevalence, 4),
        "roc_auc": round(roc, 4),
        "auprc": round(auprc, 4),
        "auprc_baseline": round(prevalence, 4),
        "log_loss": round(ll, 4),
        "brier_score": round(brier, 4),
        "ece": round(ece_eq_freq, 4),
        "ece_primary_binning": "equal_frequency",
        "ece_equal_frequency": round(ece_eq_freq, 4),
        "ece_equal_width": round(ece_eq_width, 4),
        "ece_num_bins": int(ece_bins),
        "calibration_slope": slope_int["slope"],
        "calibration_intercept": slope_int["intercept"],
        "accuracy": round(acc, 4),
        "operating_point": thr_metrics,
    }


__all__ = [
    "compute_binary_classification_metrics",
    "compute_comprehensive_predictive_metrics",
    "evaluate_repeated_cv",
]
