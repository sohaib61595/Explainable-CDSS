"""Explanation sparsity & 80%-SHAP-mass driver count index (`cdss.explain.sparsity`, L2, §4, P7).

Purpose:
    Computes top-k concentration AND the per-patient Sparsity Index (minimum features required to
    account for >= 80% of total |SHAP| mass), reporting its actual distribution against the proposal's
    3-5 driver target.
"""

from typing import Any, Dict

import numpy as np


def top_k_attribution_concentration(shap_values: np.ndarray, k: int = 3) -> float:
    """Compute fraction of total `|SHAP|` attribution captured by the top-`k` features."""
    if k <= 0:
        raise ValueError("k must be positive.")
    abs_sv = np.abs(np.asarray(shap_values, dtype=float).ravel())
    total = float(np.sum(abs_sv))
    if total <= 1e-12:
        return 0.0
    top_sum = float(np.sum(np.sort(abs_sv)[::-1][:k]))
    return round(top_sum / total, 4)


def compute_sparsity_index_80(shap_values: np.ndarray, mass_target: float = 0.80) -> int:
    """Return smallest number of features reaching `>= mass_target` of cumulative `|SHAP|` mass."""
    if not 0.0 < mass_target <= 1.0:
        raise ValueError("mass_target must lie in (0, 1].")
    abs_sv = np.sort(np.abs(np.asarray(shap_values, dtype=float).ravel()))[::-1]
    total = float(np.sum(abs_sv))
    if total <= 1e-12:
        return 0
    cum = np.cumsum(abs_sv) / total
    idx = int(np.searchsorted(cum, mass_target, side="left"))
    return min(idx + 1, len(abs_sv))


def summarize_sparsity_distribution(shap_matrix: np.ndarray, mass_target: float = 0.80) -> Dict[str, Any]:
    """Summarize Sparsity Index distribution across a cohort vs the 3-5 bedside driver target."""
    mat = np.asarray(shap_matrix, dtype=float)
    counts = np.array([compute_sparsity_index_80(row, mass_target=mass_target) for row in mat], dtype=int)
    top3_fracs = np.array([top_k_attribution_concentration(row, k=3) for row in mat], dtype=float)
    within_3_5 = float(np.mean((counts >= 3) & (counts <= 5))) if len(counts) else 0.0
    return {
        "mass_target": float(mass_target),
        "n_patients": int(len(counts)),
        "mean_drivers_for_80pct": round(float(np.mean(counts)), 2),
        "median_drivers_for_80pct": float(np.median(counts)),
        "p25_drivers_for_80pct": float(np.percentile(counts, 25)),
        "p75_drivers_for_80pct": float(np.percentile(counts, 75)),
        "min_drivers": int(np.min(counts)),
        "max_drivers": int(np.max(counts)),
        "pct_within_target_3_to_5": round(within_3_5 * 100.0, 2),
        "mean_top3_concentration": round(float(np.mean(top3_fracs)), 4),
    }


__all__ = [
    "compute_sparsity_index_80",
    "summarize_sparsity_distribution",
    "top_k_attribution_concentration",
]
