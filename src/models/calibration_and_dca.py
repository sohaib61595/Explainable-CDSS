"""
Calibration Metrics & Decision-Curve Analysis (DCA) Module (L4).
Literature trace: Gencer 2026 — Leakage-free calibration (slope, intercept, ECE, Brier) & DCA Net Benefit.
"""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss


def expected_calibration_error_equal_frequency(y_true, y_prob, n_bins: int = 10) -> float:
    """
    Computes Expected Calibration Error (ECE) over equal-frequency (quantile) bins (Appendix C primary).
    """
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    n = len(y_true)
    if n == 0:
        return 0.0

    order = np.argsort(y_prob, kind="mergesort")
    bins = np.array_split(order, min(int(n_bins), n))
    ece = 0.0
    for idx in bins:
        if len(idx) == 0:
            continue
        bin_acc = float(np.mean(y_true[idx]))
        bin_conf = float(np.mean(y_prob[idx]))
        ece += (len(idx) / n) * abs(bin_acc - bin_conf)
    return round(float(ece), 4)


def expected_calibration_error(
    y_true, y_prob, n_bins: int = 10, binning: str = "equal_width"
) -> float:
    """
    Computes Expected Calibration Error (ECE) over equal-width or equal-frequency bins (Appendix C).
    """
    if binning == "equal_frequency":
        return expected_calibration_error_equal_frequency(y_true, y_prob, n_bins=n_bins)

    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    n = len(y_true)
    if n == 0:
        return 0.0

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        low, high = bin_edges[i], bin_edges[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= low) & (y_prob <= high)
        else:
            mask = (y_prob >= low) & (y_prob < high)
        if np.any(mask):
            bin_acc = float(np.mean(y_true[mask]))
            bin_conf = float(np.mean(y_prob[mask]))
            ece += (np.sum(mask) / n) * abs(bin_acc - bin_conf)
    return round(float(ece), 4)


def calibration_slope_intercept(y_true, y_prob) -> dict:
    """
    Computes Cox calibration intercept and slope by fitting logistic regression
    of binary outcomes y_true on logit(y_prob).
    Ideal model has intercept = 0.0 and slope = 1.0.
    """
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.clip(np.asarray(y_prob, dtype=float), 1e-4, 1.0 - 1e-4)

    if len(np.unique(y_true)) < 2:
        return {"intercept": 0.0, "slope": 1.0}

    logits = np.log(y_prob / (1.0 - y_prob)).reshape(-1, 1)
    lr = LogisticRegression(C=1e6, solver="lbfgs", max_iter=1000)
    lr.fit(logits, y_true)
    return {
        "intercept": round(float(lr.intercept_[0]), 4),
        "slope": round(float(lr.coef_[0][0]), 4),
    }


def calibration_curve_bins(y_true, y_prob, n_bins: int = 10) -> list:
    """
    Returns quantile/equal-width reliability diagram points for plotting & UI.
    """
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    points = []
    for i in range(n_bins):
        low, high = bin_edges[i], bin_edges[i + 1]
        mask = (y_prob >= low) & (y_prob <= high if i == n_bins - 1 else y_prob < high)
        if np.any(mask):
            points.append({
                "bin_mid": round(float((low + high) / 2.0), 3),
                "mean_predicted_prob": round(float(np.mean(y_prob[mask])), 4),
                "fraction_positives": round(float(np.mean(y_true[mask])), 4),
                "count": int(np.sum(mask)),
            })
    return points


def compute_decision_curve(y_true, y_prob, thresholds=None) -> dict:
    """
    Decision-Curve Analysis (Vickers & Elkin; Gencer 2026):
    Net Benefit(p_t) = (TP / N) - (FP / N) * (p_t / (1 - p_t)).
    Compares CDSS model against Treat-All and Treat-None reference strategies.
    """
    if thresholds is None:
        thresholds = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90]

    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    n = len(y_true)
    prevalence = float(np.mean(y_true)) if n > 0 else 0.0

    curve = []
    superior_thresholds = []

    for pt in thresholds:
        pt = float(pt)
        if pt <= 0.0 or pt >= 1.0:
            continue
        weight = pt / (1.0 - pt)
        preds = (y_prob >= pt).astype(int)
        tp = float(np.sum((preds == 1) & (y_true == 1)))
        fp = float(np.sum((preds == 1) & (y_true == 0)))

        nb_model = (tp / n) - (fp / n) * weight
        nb_treat_all = prevalence - (1.0 - prevalence) * weight
        nb_treat_none = 0.0

        beats_baselines = (nb_model > max(nb_treat_all, nb_treat_none) + 1e-4)
        if beats_baselines:
            superior_thresholds.append(pt)

        curve.append({
            "threshold": round(pt, 2),
            "net_benefit_model": round(float(nb_model), 4),
            "net_benefit_treat_all": round(float(nb_treat_all), 4),
            "net_benefit_treat_none": 0.0,
            "beats_both_baselines": bool(beats_baselines),
        })

    return {
        "prevalence": round(prevalence, 4),
        "n_samples": int(n),
        "curve": curve,
        "useful_threshold_range": (
            [min(superior_thresholds), max(superior_thresholds)] if superior_thresholds else []
        ),
        "n_thresholds_beating_baselines": len(superior_thresholds),
    }


def full_calibration_summary(y_true, y_prob, n_bins: int = 10, thresholds=None) -> dict:
    brier = round(float(brier_score_loss(y_true, y_prob)), 4)
    ece = expected_calibration_error(y_true, y_prob, n_bins=n_bins)
    slope_int = calibration_slope_intercept(y_true, y_prob)
    bins = calibration_curve_bins(y_true, y_prob, n_bins=n_bins)
    dca = compute_decision_curve(y_true, y_prob, thresholds=thresholds)
    return {
        "brier_score": brier,
        "ece": ece,
        "calibration_slope": slope_int["slope"],
        "calibration_intercept": slope_int["intercept"],
        "reliability_bins": bins,
        "decision_curve_analysis": dca,
    }
