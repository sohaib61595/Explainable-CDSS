"""Quantitative attribution faithfulness evaluation (`cdss.explain.faithfulness`, L2, §4).

Purpose:
    Measures probability drop when top-attributed positive drivers are replaced by baseline values.
Why:
    Verifies local explanations reflect actual model sensitivity rather than arbitrary post-hoc noise.
"""

from typing import Callable

import numpy as np


def top_k_attribution_faithfulness(
    predict_proba_fn: Callable[[np.ndarray], np.ndarray],
    x_instance: np.ndarray,
    baseline_vector: np.ndarray,
    shap_values: np.ndarray,
    k: int = 3,
) -> float:
    """Compute signed probability change when masking the top-`k` risk-increasing features to baseline.

    Purpose:
        Quantifies erasure faithfulness (`p(x) - p(x_masked_top_k)`).
    Why:
        Complements TreeSHAP agreement audits by validating causal sensitivity of top explanations.

    Args:
        predict_proba_fn: Callable returning class-1 probabilities `(n,)` or `(n, 2)`.
        x_instance: Single sample 1D vector `(n_features,)`.
        baseline_vector: Training median/reference baseline vector `(n_features,)`.
        shap_values: Per-feature positive-class attribution vector `(n_features,)`.
        k: Number of top positive drivers to mask (`>= 1`).

    Returns:
        Scalar drop `p_orig - p_masked` (positive means masking risk drivers decreased predicted risk).

    Raises:
        ValueError: If input vector dimensions mismatch.

    Example:
        >>> drop = top_k_attribution_faithfulness(lambda X: X[:, 0] * 0.5, np.array([1.0, 0.0]), np.array([0.0, 0.0]), np.array([0.5, 0.0]), k=1)
    """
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
