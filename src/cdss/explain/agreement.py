"""Inter-explainer rank and top-k overlap agreement (`cdss.explain.agreement`, L2, §4).

Purpose:
    Computes Top-`k` Jaccard similarity and Spearman rank correlation between attribution vectors.
Why:
    Supports deterministic cross-checking across TreeSHAP, LIME, and EBM (`Ortigossa 2024`).
"""

from typing import Dict

import numpy as np
from scipy.stats import spearmanr


def compute_explainer_agreement(attr_a: np.ndarray, attr_b: np.ndarray, top_k: int = 3) -> Dict[str, float]:
    """Compare two feature attribution vectors using Top-`k` Jaccard overlap and Spearman rank correlation.

    Purpose:
        Quantifies multi-explainer consistency on shared prediction instances.
    Why:
        Implements L2 quantitative cross-check metrics.

    Args:
        attr_a: First attribution vector `(n_features,)`.
        attr_b: Second attribution vector `(n_features,)`.
        top_k: Number of top `|attribution|` features used for Jaccard overlap.

    Returns:
        Dictionary `{"top_k_jaccard": float, "spearman_rank_corr": float}`.

    Raises:
        ValueError: If vector lengths mismatch.

    Example:
        >>> compute_explainer_agreement(np.array([1.0, 0.2, 0.0]), np.array([0.9, 0.3, 0.1]), top_k=2)
        {'top_k_jaccard': 1.0, 'spearman_rank_corr': 1.0}
    """
    va = np.abs(np.asarray(attr_a, dtype=float).ravel())
    vb = np.abs(np.asarray(attr_b, dtype=float).ravel())
    if len(va) != len(vb):
        raise ValueError("Attribution vectors must have equal length.")
    k_eff = max(1, min(top_k, len(va)))
    set_a = set(np.argsort(va)[::-1][:k_eff].tolist())
    set_b = set(np.argsort(vb)[::-1][:k_eff].tolist())
    jaccard = len(set_a.intersection(set_b)) / max(1, len(set_a.union(set_b)))
    rho, _ = spearmanr(va, vb)
    rho_val = 0.0 if np.isnan(rho) else float(rho)
    return {"top_k_jaccard": round(jaccard, 4), "spearman_rank_corr": round(rho_val, 4)}
