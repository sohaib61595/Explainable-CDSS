"""
Evaluation, Benchmarking & Honest Statistics Module (L1 & L4).
Rules:
  - Small data -> honest statistics (Repeated Stratified K-Fold CV 5x3 = 15 folds + 1,000 bootstrap CIs).
  - Calibration metrics (Brier score, ECE, Calibration Slope & Intercept) & Decision-Curve Analysis (Gencer 2026).
  - Wall-clock CPU timing per fit and inference latency per patient.
"""

import time
import numpy as np
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.metrics import (
    roc_auc_score,
    brier_score_loss,
    accuracy_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

from src.config import CONFIG, SEED
from src.models.calibration_and_dca import (
    expected_calibration_error,
    calibration_slope_intercept,
    calibration_curve_bins,
    compute_decision_curve,
)


def bootstrap_metric_ci(y_true, y_prob, y_pred, metric_fn, n_bootstraps=1000, ci=0.95, seed=SEED):
    rng = np.random.RandomState(seed)
    scores = []
    n_samples = len(y_true)

    for _ in range(n_bootstraps):
        idx = rng.randint(0, n_samples, n_samples)
        if len(np.unique(y_true[idx])) < 2:
            continue
        score = metric_fn(y_true[idx], y_prob[idx], y_pred[idx])
        scores.append(score)

    if len(scores) == 0:
        return [0.0, 0.0]

    alpha = (1.0 - ci) / 2.0
    lower = float(np.percentile(scores, alpha * 100))
    upper = float(np.percentile(scores, (1.0 - alpha) * 100))
    return [round(lower, 4), round(upper, 4)]


def evaluate_repeated_cv(
    pipeline_builder,
    X,
    y,
    classifier_cls,
    clf_kwargs,
    n_splits=5,
    n_repeats=3,
    seed=SEED,
    return_oof=False,
):
    rskf = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=seed)

    oof_probs = np.zeros(len(y))
    oof_counts = np.zeros(len(y))

    fold_aucs = []
    fold_fit_secs = []
    fold_inf_ms = []

    for fold_idx, (train_idx, val_idx) in enumerate(rskf.split(X, y)):
        X_train, y_train = X.iloc[train_idx], y[train_idx]
        X_val, y_val = X.iloc[val_idx], y[val_idx]

        kwargs = dict(clf_kwargs)
        clf_name = classifier_cls.__name__
        if "CatBoost" in clf_name:
            kwargs["random_seed"] = seed + fold_idx
        else:
            kwargs["random_state"] = seed + fold_idx

        clf = classifier_cls(**kwargs)
        _, _, _, pipeline = pipeline_builder(clf)

        t0 = time.perf_counter()
        pipeline.fit(X_train, y_train)
        fit_dt = time.perf_counter() - t0
        fold_fit_secs.append(fit_dt)

        t1 = time.perf_counter()
        probs = pipeline.predict_proba(X_val)[:, 1]
        inf_dt_ms = ((time.perf_counter() - t1) * 1000.0) / max(len(X_val), 1)
        fold_inf_ms.append(inf_dt_ms)

        oof_probs[val_idx] += probs
        oof_counts[val_idx] += 1

        fold_aucs.append(roc_auc_score(y_val, probs))

    oof_avg = oof_probs / oof_counts
    final_preds = (oof_avg >= 0.5).astype(int)

    mean_auc = float(roc_auc_score(y, oof_avg))
    mean_brier = float(brier_score_loss(y, oof_avg))
    mean_ece = expected_calibration_error(
        y, oof_avg, n_bins=CONFIG["calibration_and_dca"]["ece_num_bins"]
    )
    slope_int = calibration_slope_intercept(y, oof_avg)
    mean_acc = float(accuracy_score(y, final_preds))
    mean_f1 = float(f1_score(y, final_preds, zero_division=0))
    mean_sens = float(recall_score(y, final_preds, zero_division=0))

    tn, fp, fn, tp = confusion_matrix(y, final_preds, labels=[0, 1]).ravel()
    spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0

    n_boot = CONFIG["cross_validation"]["bootstrap_iterations"]
    auc_ci = bootstrap_metric_ci(y, oof_avg, final_preds, lambda yt, yp, ypred: roc_auc_score(yt, yp), n_bootstraps=n_boot, seed=seed)
    brier_ci = bootstrap_metric_ci(y, oof_avg, final_preds, lambda yt, yp, ypred: brier_score_loss(yt, yp), n_bootstraps=n_boot, seed=seed)
    ece_ci = bootstrap_metric_ci(y, oof_avg, final_preds, lambda yt, yp, ypred: expected_calibration_error(yt, yp, n_bins=10), n_bootstraps=n_boot, seed=seed)
    acc_ci = bootstrap_metric_ci(y, oof_avg, final_preds, lambda yt, yp, ypred: accuracy_score(yt, ypred), n_bootstraps=n_boot, seed=seed)
    f1_ci = bootstrap_metric_ci(y, oof_avg, final_preds, lambda yt, yp, ypred: f1_score(yt, ypred, zero_division=0), n_bootstraps=n_boot, seed=seed)
    sens_ci = bootstrap_metric_ci(y, oof_avg, final_preds, lambda yt, yp, ypred: recall_score(yt, ypred, zero_division=0), n_bootstraps=n_boot, seed=seed)

    dca_res = compute_decision_curve(
        y, oof_avg, thresholds=CONFIG["calibration_and_dca"]["dca_thresholds"]
    )
    rel_bins = calibration_curve_bins(
        y, oof_avg, n_bins=CONFIG["calibration_and_dca"]["ece_num_bins"]
    )

    metrics = {
        "n_samples": int(len(y)),
        "n_splits": n_splits,
        "n_repeats": n_repeats,
        "total_folds_evaluated": int(n_splits * n_repeats),
        "roc_auc": round(mean_auc, 4),
        "roc_auc_95ci": auc_ci,
        "roc_auc_fold_std": round(float(np.std(fold_aucs)), 4),
        "brier_score": round(mean_brier, 4),
        "brier_score_95ci": brier_ci,
        "ece": mean_ece,
        "ece_95ci": ece_ci,
        "calibration_slope": slope_int["slope"],
        "calibration_intercept": slope_int["intercept"],
        "accuracy": round(mean_acc, 4),
        "accuracy_95ci": acc_ci,
        "sensitivity_recall": round(mean_sens, 4),
        "sensitivity_95ci": sens_ci,
        "specificity": round(spec, 4),
        "f1_score": round(mean_f1, 4),
        "f1_score_95ci": f1_ci,
        "fit_time_sec_mean": round(float(np.mean(fold_fit_secs)), 4),
        "inference_latency_ms_per_patient": round(float(np.mean(fold_inf_ms)), 4),
        "confusion_matrix": {
            "true_negative": int(tn),
            "false_positive": int(fp),
            "false_negative": int(fn),
            "true_positive": int(tp),
        },
        "calibration_curve_bins": rel_bins,
        "decision_curve_analysis": dca_res,
    }

    if return_oof:
        return metrics, oof_avg
    return metrics
