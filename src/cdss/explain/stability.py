"""Physiologic-bounded Gaussian-noise & binary-flip explanation stability (`cdss.explain.stability`, L8, §4, P7).

Purpose:
    Adds noise scaled to a fraction (`1%–5%`) of each feature's training SD while respecting
    physiological bounds from `FeatureSpec` and flipping binary indicators with small probability
    `p_flip`, re-explaining perturbed patients and reporting Spearman/Kendall attribution correlation,
    Top-3 Jaccard stability, and prediction flip/delta stability (Schwarz 2025).
"""

from typing import Any, Callable, Dict, Optional, Sequence

import numpy as np
from scipy.stats import kendalltau, spearmanr

from cdss.data.schema import FeatureSpec
from src.audit.robustness_and_bias import run_gaussian_noise_audit


def evaluate_physiologic_perturbation_stability(
    predict_proba_fn: Callable[[np.ndarray], np.ndarray],
    explain_fn: Callable[[np.ndarray], np.ndarray],
    X_eval: np.ndarray,
    X_train_ref: np.ndarray,
    feature_names: Sequence[str],
    feature_specs: Optional[Sequence[FeatureSpec]] = None,
    noise_frac: float = 0.05,
    binary_flip_prob: float = 0.02,
    n_repeats: int = 10,
    seed: int = 42,
) -> Dict[str, Any]:
    """Perturb continuous features (within valid bounds) and binary flags, measuring SHAP & risk stability."""
    X_ev = np.asarray(X_eval, dtype=float)
    X_tr = np.asarray(X_train_ref, dtype=float)
    n_samples, n_feats = X_ev.shape
    spec_map = {s.name: s for s in (feature_specs or [])}
    rng = np.random.RandomState(seed)

    train_sd = np.nanstd(X_tr, axis=0)
    train_sd = np.where(train_sd < 1e-8, 1.0, train_sd)

    is_binary = np.zeros(n_feats, dtype=bool)
    min_bounds = np.full(n_feats, -np.inf)
    max_bounds = np.full(n_feats, np.inf)
    for j, fname in enumerate(feature_names):
        col_vals = np.unique(X_tr[~np.isnan(X_tr[:, j]), j])
        if len(col_vals) <= 2 and set(np.round(col_vals, 4)).issubset({0.0, 1.0}):
            is_binary[j] = True
        sp = spec_map.get(str(fname))
        if sp is not None:
            if sp.valid_min is not None:
                min_bounds[j] = float(sp.valid_min)
            if sp.valid_max is not None:
                max_bounds[j] = float(sp.valid_max)

    clean_probs = np.asarray(predict_proba_fn(X_ev), dtype=float)[:, 1]
    clean_preds = (clean_probs >= 0.5).astype(int)
    clean_shap = np.asarray(explain_fn(X_ev), dtype=float)
    k_eff = max(1, min(3, n_feats))
    clean_top3 = [set(np.argsort(-np.abs(row))[:k_eff].tolist()) for row in clean_shap]

    spearmans, kendalls, top3_jaccards, pred_flips, prob_deltas = [], [], [], [], []
    for _ in range(n_repeats):
        X_pert = X_ev.copy()
        for j in range(n_feats):
            if is_binary[j]:
                flip_mask = rng.rand(n_samples) < binary_flip_prob
                X_pert[flip_mask, j] = 1.0 - X_pert[flip_mask, j]
            else:
                jitter = rng.normal(loc=0.0, scale=noise_frac * float(train_sd[j]), size=n_samples)
                X_pert[:, j] = np.clip(X_pert[:, j] + jitter, min_bounds[j], max_bounds[j])

        p_probs = np.asarray(predict_proba_fn(X_pert), dtype=float)[:, 1]
        p_preds = (p_probs >= 0.5).astype(int)
        p_shap = np.asarray(explain_fn(X_pert), dtype=float)

        pred_flips.append(float(np.mean(p_preds != clean_preds)))
        prob_deltas.append(float(np.mean(np.abs(p_probs - clean_probs))))

        for idx in range(n_samples):
            a_vec = np.abs(clean_shap[idx])
            b_vec = np.abs(p_shap[idx])
            if np.std(a_vec) > 0 and np.std(b_vec) > 0:
                rho, _ = spearmanr(a_vec, b_vec)
                tau, _ = kendalltau(a_vec, b_vec)
                if not np.isnan(rho):
                    spearmans.append(float(rho))
                if not np.isnan(tau):
                    kendalls.append(float(tau))
            p_top3 = set(np.argsort(-b_vec)[:k_eff].tolist())
            inter = len(clean_top3[idx].intersection(p_top3))
            union = len(clean_top3[idx].union(p_top3))
            top3_jaccards.append(inter / max(union, 1))

    return {
        "noise_sd_fraction": float(noise_frac),
        "binary_flip_prob": float(binary_flip_prob),
        "n_repeats": int(n_repeats),
        "mean_attribution_spearman_rho": round(float(np.mean(spearmans)) if spearmans else 1.0, 4),
        "mean_attribution_kendall_tau": round(float(np.mean(kendalls)) if kendalls else 1.0, 4),
        "mean_top3_jaccard_stability": round(float(np.mean(top3_jaccards)) if top3_jaccards else 1.0, 4),
        "mean_prediction_flip_rate": round(float(np.mean(pred_flips)), 4),
        "mean_abs_prob_delta": round(float(np.mean(prob_deltas)), 4),
    }


__all__ = ["evaluate_physiologic_perturbation_stability", "run_gaussian_noise_audit"]
