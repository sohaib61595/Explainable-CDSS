"""Explanation sparsity & concentration metric (`cdss.explain.sparsity`, L2, §4).

Purpose:
    Quantifies how tightly an explanation concentrates mass into top-`k` clinically readable factors.
Why:
    Evaluates bedside cognitive load of SHAP explanations in primary-care consultations.
"""

import numpy as np


def top_k_attribution_concentration(shap_values: np.ndarray, k: int = 3) -> float:
    """Compute fraction of total `|SHAP|` attribution captured by the top-`k` features.

    Purpose:
        Measures explanation conciseness in `[0.0, 1.0]`.
    Why:
        High concentration aids rapid point-of-care interpretation under primary-care time limits.

    Args:
        shap_values: Attribution vector `(n_features,)`.
        k: Number of leading drivers evaluated (`>= 1`).

    Returns:
        Proportion of total absolute attribution mass captured by top-`k` predictors.

    Raises:
        ValueError: If `k <= 0`.

    Example:
        >>> top_k_attribution_concentration(np.array([0.8, 0.15, 0.05]), k=1)
        0.8
    """
    if k <= 0:
        raise ValueError("k must be positive.")
    abs_sv = np.abs(np.asarray(shap_values, dtype=float).ravel())
    total = float(np.sum(abs_sv))
    if total <= 1e-12:
        return 0.0
    top_sum = float(np.sum(np.sort(abs_sv)[::-1][:k]))
    return round(top_sum / total, 4)
