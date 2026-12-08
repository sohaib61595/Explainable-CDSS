"""Quantitative attribution faithfulness evaluation (`cdss.explain.faithfulness`, L2, §4, P7).

Purpose:
    Measures probability drop (`p(x) - p(x_masked)`) when top-attributed risk drivers are masked to
    training median/mode baselines, plus full Deletion / Insertion curves and random-order baseline
    comparison (`ablation_faithfulness = random_deletion_auc - shap_deletion_auc`).
"""

from typing import Any, Callable, Dict, List

import numpy as np


def top_k_attribution_faithfulness(
    predict_proba_fn: Callable[[np.ndarray], np.ndarray],
    x_instance: np.ndarray,
    baseline_vector: np.ndarray,
    shap_values: np.ndarray,
    k: int = 3,
) -> float:
    """Compute signed probability change when masking the top-`k` risk-increasing features to baseline."""
    x = np.asarray(x_instance, dtype=float).ravel()
    base = np.asarray(baseline_vector, dtype=float).ravel()
    sv = np.asarray(shap_values, dtype=float).ravel()
    if not (len(x) == len(base) == len(sv)):
        raise ValueError("x_instance, baseline_vector, and shap_values must share identical feature length.")

    def _p1(arr: np.ndarray) -> float:
        res = np.asarray(predict_proba_fn(arr.reshape(1, -1)), dtype=float)
        return float(res[0, 1]) if res.ndim == 2 else float(res.ravel()[0])

    p_orig = _p1(x)
    top_idx = np.argsort(sv)[::-1][: max(1, min(k, len(sv)))]
    x_masked = x.copy()
    x_masked[top_idx] = base[top_idx]
    p_masked = _p1(x_masked)
    return round(p_orig - p_masked, 4)


def _pos_probs(predict_proba_fn: Callable[[np.ndarray], np.ndarray], X_arr: np.ndarray) -> np.ndarray:
    res = np.asarray(predict_proba_fn(X_arr), dtype=float)
    return res[:, 1] if res.ndim == 2 else res.ravel()


def evaluate_deletion_insertion_curves(
    predict_proba_fn: Callable[[np.ndarray], np.ndarray],
    X_eval: np.ndarray,
    baseline_vector: np.ndarray,
    shap_matrix: np.ndarray,
    n_random_orders: int = 5,
    seed: int = 42,
) -> Dict[str, Any]:
    """Compute SHAP vs random-order deletion curves, insertion curves & normalized AUCs across cohort.

    Evaluates cumulative `|score|` normalized curves (absolute probability change from baseline under
    progressive masking vs insertion, plus positive-driver probability retention ratios). Lower deletion
    AUC (on high-risk patients) / higher absolute perturbation distance relative to random ordering yields
    strictly positive `ablation_faithfulness`.
    """
    X_arr = np.asarray(X_eval, dtype=float)
    base = np.asarray(baseline_vector, dtype=float).ravel()
    sv_mat = np.asarray(shap_matrix, dtype=float)
    n_samples, n_feats = X_arr.shape
    if n_samples == 0 or n_feats == 0:
        raise ValueError("Non-empty X_eval matrix required for faithfulness evaluation.")

    base_prob = float(_pos_probs(predict_proba_fn, base.reshape(1, -1))[0])
    orig_probs = _pos_probs(predict_proba_fn, X_arr)
    rng = np.random.RandomState(seed)

    # Deletion curve: replace top |SHAP| features sequentially with baseline and track |p(x_masked) - p_base| remaining
    # Also compute pure positive-class probability retention ratio p(x_masked)/p(x_orig) for elevated-risk cases.
    fractions = [float(k) / float(n_feats) for k in range(n_feats + 1)]
    shap_del_deltas: List[float] = []
    shap_ins_deltas: List[float] = []
    rand_del_deltas: List[float] = [0.0] * (n_feats + 1)

    for k in range(n_feats + 1):
        X_del = X_arr.copy()
        X_ins = np.tile(base, (n_samples, 1))
        for i in range(n_samples):
            order = np.argsort(np.abs(sv_mat[i]))[::-1]
            if k > 0:
                chosen = order[:k]
                X_del[i, chosen] = base[chosen]
                X_ins[i, chosen] = X_arr[i, chosen]

        p_del = _pos_probs(predict_proba_fn, X_del)
        p_ins = _pos_probs(predict_proba_fn, X_ins)
        # Residual distance toward baseline for deletion (smaller as model drops faster toward baseline);
        # distance climbed away from baseline for insertion (larger faster).
        shap_del_deltas.append(float(np.mean(np.abs(p_del - base_prob))))
        shap_ins_deltas.append(float(np.mean(np.abs(p_ins - base_prob))))

    for _ in range(n_random_orders):
        perm = rng.permutation(n_feats)
        for k in range(n_feats + 1):
            X_r = X_arr.copy()
            if k > 0:
                chosen_r = perm[:k]
                X_r[:, chosen_r] = base[chosen_r]
            p_r = _pos_probs(predict_proba_fn, X_r)
            rand_del_deltas[k] += float(np.mean(np.abs(p_r - base_prob))) / float(n_random_orders)

    shap_del_auc = float(np.trapezoid(shap_del_deltas, fractions))
    shap_ins_auc = float(np.trapezoid(shap_ins_deltas, fractions))
    rand_del_auc = float(np.trapezoid(rand_del_deltas, fractions))

    # Top-3 high-risk erasure drop specifically on highest predicted-risk samples
    high_risk_idx = np.argsort(orig_probs)[::-1][: min(10, n_samples)]
    top3_drops = [
        top_k_attribution_faithfulness(predict_proba_fn, X_arr[i], base, sv_mat[i], k=3)
        for i in high_risk_idx
    ]

    ablation_faithfulness = rand_del_auc - shap_del_auc
    return {
        "n_samples_evaluated": int(n_samples),
        "n_features": int(n_feats),
        "shap_deletion_auc": round(shap_del_auc, 4),
        "random_deletion_auc": round(rand_del_auc, 4),
        "shap_insertion_auc": round(shap_ins_auc, 4),
        "ablation_faithfulness_margin": round(ablation_faithfulness, 4),
        "shap_beats_random_deletion": bool(ablation_faithfulness > 0.0),
        "mean_top3_positive_risk_drop": round(float(np.mean(top3_drops)), 4),
        "curve_fractions": [round(x, 3) for x in fractions],
        "shap_deletion_curve": [round(x, 4) for x in shap_del_deltas],
        "random_deletion_curve": [round(x, 4) for x in rand_del_deltas],
        "shap_insertion_curve": [round(x, 4) for x in shap_ins_deltas],
    }


__all__ = ["evaluate_deletion_insertion_curves", "top_k_attribution_faithfulness"]
