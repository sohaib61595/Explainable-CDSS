"""Decision threshold selection & risk-band helpers (`cdss.models.thresholds`, L4, §4, P5).

Purpose:
    Selects clinical operating thresholds strictly on OOF predictions:
      (a) F-beta (`beta=2.0`) maximizing cutoff;
      (b) Fixed Sensitivity >= 0.90 cutoff (with exact specificity reported);
      (c) Decision-curve Net-Benefit-optimal range vs Treat-All and Treat-None;
    while mapping continuous probabilities into config-driven risk bands for the UI.
Why:
    Decouples threshold selection from test labels and exposes all three P5 operating points inside bundles.
"""

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.metrics import confusion_matrix, roc_curve

from cdss.config import get_global_config
from src.models.calibration_and_dca import compute_decision_curve


def select_youden_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Compute optimal binary cutoff maximizing Youden's J statistic (`TPR - FPR`)."""
    if len(np.unique(y_true)) < 2:
        raise ValueError("Need both positive and negative classes to select Youden threshold.")
    fpr, tpr, thresholds = roc_curve(y_true, y_prob)
    j_scores = tpr - fpr
    best_idx = int(np.argmax(j_scores))
    thr = float(thresholds[best_idx])
    return round(min(max(thr, 0.01), 0.99), 4)


def compute_threshold_confusion_metrics(
    y_true: np.ndarray, y_prob: np.ndarray, threshold: float, beta: float = 2.0
) -> Dict[str, Any]:
    """Compute sensitivity, specificity, PPV, NPV, F-beta, and confusion counts at `threshold`."""
    y_arr = np.asarray(y_true, dtype=int)
    p_arr = np.asarray(y_prob, dtype=float)
    y_pred = (p_arr >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_arr, y_pred, labels=[0, 1]).ravel()
    sens = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    ppv = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
    npv = float(tn / (tn + fn)) if (tn + fn) > 0 else 0.0
    b2 = beta * beta
    denom = b2 * ppv + sens
    f_beta = ((1.0 + b2) * ppv * sens / denom) if denom > 0 else 0.0
    return {
        "threshold": round(float(threshold), 4),
        "sensitivity": round(sens, 4),
        "specificity": round(spec, 4),
        "ppv": round(ppv, 4),
        "npv": round(npv, 4),
        "f2_score": round(float(f_beta), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def compute_operating_thresholds(
    y_true_oof: np.ndarray,
    y_prob_oof: np.ndarray,
    dca_thresholds: Optional[List[float]] = None,
) -> Dict[str, Any]:
    """Compute all three P5 out-of-fold clinical operating points plus DCA net-benefit range.

    Returns:
        Dictionary with keys `f2_optimal`, `fixed_sensitivity_90`, and `dca_optimal_range`.
    """
    y_arr = np.asarray(y_true_oof, dtype=int)
    p_arr = np.asarray(y_prob_oof, dtype=float)
    if len(np.unique(y_arr)) < 2:
        raise ValueError("Both classes required to compute OOF operating thresholds.")

    grid = np.linspace(0.05, 0.95, 91)
    evaluated = [compute_threshold_confusion_metrics(y_arr, p_arr, float(t), beta=2.0) for t in grid]

    best_f2 = max(evaluated, key=lambda item: float(item["f2_score"]))

    sens90_candidates = [item for item in evaluated if float(item["sensitivity"]) >= 0.90]
    if sens90_candidates:
        best_s90 = dict(max(sens90_candidates, key=lambda item: float(item["threshold"])))
        best_s90["target_sensitivity_met"] = True
    else:
        best_s90 = dict(max(evaluated, key=lambda item: float(item["sensitivity"])))
        best_s90["target_sensitivity_met"] = False

    if dca_thresholds is None:
        dca_thresholds = list(get_global_config()["calibration_and_dca"]["dca_thresholds"])
    dca = compute_decision_curve(y_arr, p_arr, thresholds=dca_thresholds)
    sup = [float(t) for t in dca.get("superior_thresholds", [])]
    if sup:
        dca_min, dca_max = round(min(sup), 4), round(max(sup), 4)
        best_pt = max(
            [c for c in dca["curve"] if float(c["threshold"]) in sup],
            key=lambda c: float(c["net_benefit_model"]) - float(c["net_benefit_treat_all"]),
        )["threshold"]
    else:
        dca_min, dca_max = 0.20, 0.50
        best_pt = float(best_f2["threshold"])

    dca_summary = compute_threshold_confusion_metrics(y_arr, p_arr, float(best_pt), beta=2.0)
    dca_summary["optimal_range_min"] = dca_min
    dca_summary["optimal_range_max"] = dca_max
    dca_summary["superior_threshold_count"] = len(sup)

    return {
        "f2_optimal": best_f2,
        "fixed_sensitivity_90": best_s90,
        "dca_optimal_range": dca_summary,
    }


def assign_risk_band(prob: float) -> Tuple[str, str]:
    """Assign risk band key and label from `configs/global.yaml` cutoffs."""
    p = prob / 100.0 if prob > 1.0 else prob
    bands = get_global_config()["risk_bands"]
    if p >= float(bands["high_max"]):
        return "critical", f"Critical Risk (>= {bands['high_max']:.2f})"
    if p >= float(bands["moderate_max"]):
        return "high", f"High Risk (>= {bands['moderate_max']:.2f})"
    if p >= float(bands["low_max"]):
        return "moderate", f"Moderate Risk (>= {bands['low_max']:.2f})"
    return "low", f"Low Risk (< {bands['low_max']:.2f})"


__all__ = [
    "assign_risk_band",
    "compute_operating_thresholds",
    "compute_threshold_confusion_metrics",
    "select_youden_threshold",
]
