"""Inter-explainer rank and top-k overlap agreement (`cdss.explain.agreement`, L2, §4, P7).

Purpose:
    Computes Top-`k` Jaccard similarity, Spearman rank correlation, and Kendall tau-b across
    TreeSHAP, LIME, and EBM per instance and aggregated over cohorts (Ortigossa 2024).
"""

from typing import Any, Dict, List

import numpy as np
from scipy.stats import kendalltau, spearmanr


def compute_explainer_agreement(attr_a: np.ndarray, attr_b: np.ndarray, top_k: int = 3) -> Dict[str, float]:
    """Compare two attribution vectors via Top-`k` Jaccard overlap, Spearman rho, and Kendall tau."""
    va = np.abs(np.asarray(attr_a, dtype=float).ravel())
    vb = np.abs(np.asarray(attr_b, dtype=float).ravel())
    if len(va) != len(vb):
        raise ValueError("Attribution vectors must have equal length.")
    k_eff = max(1, min(top_k, len(va)))
    set_a = set(np.argsort(va)[::-1][:k_eff].tolist())
    set_b = set(np.argsort(vb)[::-1][:k_eff].tolist())
    jaccard = len(set_a.intersection(set_b)) / max(1, len(set_a.union(set_b)))
    rho, _ = spearmanr(va, vb)
    tau, _ = kendalltau(va, vb)
    rho_val = 0.0 if np.isnan(rho) else float(rho)
    tau_val = 0.0 if np.isnan(tau) else float(tau)
    return {
        "top_k_jaccard": round(jaccard, 4),
        "spearman_rank_corr": round(rho_val, 4),
        "kendall_tau": round(tau_val, 4),
    }


def _aggregate_pair(mat_a: np.ndarray, mat_b: np.ndarray, top_k: int) -> Dict[str, Any]:
    per_patient: List[Dict[str, float]] = [
        compute_explainer_agreement(mat_a[i], mat_b[i], top_k=top_k) for i in range(len(mat_a))
    ]
    return {
        "mean_top3_jaccard": round(float(np.mean([p["top_k_jaccard"] for p in per_patient])), 4),
        "mean_spearman_rho": round(float(np.mean([p["spearman_rank_corr"] for p in per_patient])), 4),
        "mean_kendall_tau": round(float(np.mean([p["kendall_tau"] for p in per_patient])), 4),
        "per_patient": per_patient,
    }


def compute_tri_explainer_agreement(
    shap_mat: np.ndarray, lime_mat: np.ndarray, ebm_mat: np.ndarray, top_k: int = 3
) -> Dict[str, Any]:
    """Compute per-patient and aggregated Spearman/Kendall/Top-3 overlap across SHAP, LIME, and EBM."""
    return {
        "n_instances": int(len(shap_mat)),
        "shap_vs_lime": _aggregate_pair(shap_mat, lime_mat, top_k=top_k),
        "shap_vs_ebm": _aggregate_pair(shap_mat, ebm_mat, top_k=top_k),
        "lime_vs_ebm": _aggregate_pair(lime_mat, ebm_mat, top_k=top_k),
    }


__all__ = ["compute_explainer_agreement", "compute_tri_explainer_agreement"]
