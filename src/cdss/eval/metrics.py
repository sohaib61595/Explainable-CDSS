"""Core repeated-CV discrimination & error evaluation wrappers (`cdss.eval.metrics`, L1 & L4, §4).

Purpose:
    Re-exports `evaluate_repeated_cv` alongside pure binary metric computation.
Why:
    Provides standardized 5x3 Repeated Stratified CV evaluation under honest statistics (Rule #4).
"""

from typing import Dict

import numpy as np
from sklearn.metrics import accuracy_score, brier_score_loss, recall_score, roc_auc_score

from src.models.evaluate import evaluate_repeated_cv


def compute_binary_classification_metrics(
    y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5
) -> Dict[str, float]:
    """Compute core discrimination and probabilistic classification metrics cleanly.

    Purpose:
        Provides a single verified helper returning AUC, Brier, Accuracy, and Sensitivity.
    Why:
        Avoids duplicating metric dictionary logic across ablations and evaluation modules.

    Args:
        y_true: Binary target labels `{0, 1}`.
        y_prob: Predicted positive-class probabilities `[0, 1]`.
        threshold: Operating probability cutoff (default `0.5`).

    Returns:
        Dictionary of rounded metric values.

    Raises:
        ValueError: If `y_true` contains fewer than two classes.

    Example:
        >>> m = compute_binary_classification_metrics(np.array([0, 1]), np.array([0.2, 0.8]))
    """
    if len(np.unique(y_true)) < 2:
        raise ValueError("Both classes required to compute ROC-AUC.")
    preds = (np.asarray(y_prob, dtype=float) >= threshold).astype(int)
    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "accuracy": round(float(accuracy_score(y_true, preds)), 4),
        "sensitivity_recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
    }


__all__ = ["evaluate_repeated_cv", "compute_binary_classification_metrics"]
