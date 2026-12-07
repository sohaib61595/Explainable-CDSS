"""
Robustness (Gaussian Noise Perturbation) & Demographic Subgroup Bias Audit (L8).
Literature trace: Schwarz 2025 — model risk auditing requiring subgroup disparity checks
and continuous noise perturbation stability.
"""

import numpy as np
import pandas as pd
import shap
from sklearn.metrics import roc_auc_score, accuracy_score, brier_score_loss, recall_score, confusion_matrix

from src.config import CONFIG, SEED
from src.models.explain import _extract_positive_shap_matrix


def run_gaussian_noise_audit(
    pipeline,
    X_sample,
    feature_names: list,
    sigmas=None,
    n_repeats: int = 10,
    seed: int = SEED,
) -> dict:
    """
    Applies Gaussian noise N(0, (sigma * train_std)^2) to preprocessed features
    and measures decision flip rate, mean probability delta, and Top-3 TreeSHAP rank stability.
    """
    if sigmas is None:
        sigmas = CONFIG["robustness_and_bias"]["noise_sigmas"]

    rng = np.random.RandomState(seed)
    upstream = pipeline[:-1]
    clf = pipeline.named_steps["classifier"]

    X_clean = np.asarray(upstream.transform(X_sample), dtype=float)
    X_sub = X_clean[:min(60, len(X_clean))]
    clean_probs = clf.predict_proba(X_sub)[:, 1]
    clean_preds = (clean_probs >= 0.5).astype(int)

    explainer = shap.TreeExplainer(clf)
    clean_shap, _ = _extract_positive_shap_matrix(explainer, X_sub)
    clean_top3 = [set(np.argsort(-np.abs(row))[:3].tolist()) for row in clean_shap]

    col_stds = np.std(X_clean, axis=0)
    col_stds[col_stds < 1e-6] = 1.0

    noise_report = {}
    for sigma in sigmas:
        flip_rates = []
        abs_deltas = []
        shap_jaccards = []

        for _ in range(n_repeats):
            noise = rng.normal(loc=0.0, scale=sigma * col_stds, size=X_sub.shape)
            X_noisy = X_sub + noise
            noisy_probs = clf.predict_proba(X_noisy)[:, 1]
            noisy_preds = (noisy_probs >= 0.5).astype(int)

            flip_rates.append(float(np.mean(noisy_preds != clean_preds)))
            abs_deltas.append(float(np.mean(np.abs(noisy_probs - clean_probs))))

            noisy_shap, _ = _extract_positive_shap_matrix(explainer, X_noisy)
            for idx, n_row in enumerate(noisy_shap):
                n_top3 = set(np.argsort(-np.abs(n_row))[:3].tolist())
                inter = len(clean_top3[idx].intersection(n_top3))
                union = len(clean_top3[idx].union(n_top3))
                shap_jaccards.append(inter / max(union, 1))

        noise_report[f"sigma_{sigma:.2f}"] = {
            "sigma_multiplier": float(sigma),
            "n_mc_repeats": n_repeats,
            "mean_prediction_flip_rate": round(float(np.mean(flip_rates)), 4),
            "mean_abs_prob_delta": round(float(np.mean(abs_deltas)), 4),
            "mean_top3_shap_jaccard_stability": round(float(np.mean(shap_jaccards)), 4),
        }

    return noise_report


def _subgroup_metrics(y_true, y_prob):
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    y_pred = (y_prob >= 0.5).astype(int)
    n = len(y_true)
    if n < 10 or len(np.unique(y_true)) < 2:
        return {"n_samples": int(n), "status": "INSUFFICIENT_CLASS_SUPPORT"}

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0
    spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    return {
        "n_samples": int(n),
        "positive_rate": round(float(np.mean(y_true)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "sensitivity": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(spec, 4),
        "false_negative_rate": round(fnr, 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
    }


def run_subgroup_bias_audit(dataset_id: str, X_raw_numeric: pd.DataFrame, y: np.ndarray, oof_probs: np.ndarray) -> dict:
    """
    Computes demographic & comorbidity subgroup fairness/bias disparity metrics on OOF predictions.
    """
    subgroups = {}

    if "age" in X_raw_numeric.columns:
        ages = pd.to_numeric(X_raw_numeric["age"], errors="coerce").fillna(55.0)
        young_mask = (ages < 55).values
        old_mask = (ages >= 55).values
        subgroups["age_lt_55"] = _subgroup_metrics(y[young_mask], oof_probs[young_mask])
        subgroups["age_ge_55"] = _subgroup_metrics(y[old_mask], oof_probs[old_mask])

    if "gender" in X_raw_numeric.columns:
        g = X_raw_numeric["gender"].values
        subgroups["sex_male"] = _subgroup_metrics(y[g == 1.0], oof_probs[g == 1.0])
        subgroups["sex_female"] = _subgroup_metrics(y[g == 0.0], oof_probs[g == 0.0])
    elif "sex" in X_raw_numeric.columns:
        s = X_raw_numeric["sex"].values
        subgroups["sex_male"] = _subgroup_metrics(y[s == 1.0], oof_probs[s == 1.0])
        subgroups["sex_female"] = _subgroup_metrics(y[s == 0.0], oof_probs[s == 0.0])

    if "dm" in X_raw_numeric.columns:
        dm = X_raw_numeric["dm"].fillna(0.0).values
        subgroups["comorbid_diabetes"] = _subgroup_metrics(y[dm == 1.0], oof_probs[dm == 1.0])
        subgroups["non_diabetic"] = _subgroup_metrics(y[dm == 0.0], oof_probs[dm == 0.0])

    # Disparity computation among valid subgroups
    valid_aucs = [v["roc_auc"] for v in subgroups.values() if "roc_auc" in v]
    valid_fnrs = [v["false_negative_rate"] for v in subgroups.values() if "false_negative_rate" in v]

    max_auc_gap = round(float(max(valid_aucs) - min(valid_aucs)), 4) if len(valid_aucs) >= 2 else 0.0
    max_fnr_gap = round(float(max(valid_fnrs) - min(valid_fnrs)), 4) if len(valid_fnrs) >= 2 else 0.0

    return {
        "dataset_id": dataset_id,
        "subgroups": subgroups,
        "disparity_summary": {
            "max_auc_gap": max_auc_gap,
            "max_fnr_gap": max_fnr_gap,
            "note": (
                "Subgroup gaps exceeding 0.10 FNR are flagged in the AI Care Label for clinician awareness (Schwarz 2025)."
                if subgroups else
                "Dataset lacks demographic sex/age headers (e.g. anonymized triage vitals export) — recorded as NOT AVAILABLE."
            ),
        },
    }
