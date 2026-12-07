"""Physiological plausibility & quantile/bounds winsorizer (`cdss.features.outliers`, §3.4, §4).

Purpose:
    Provides leak-free fold-fitted quantile/clinical-bounds clipping and ED unit normalization (°C -> °F).
Why:
    Prevents impossible vital values (e.g., `o2sat > 100`, `sbp < 30`) from corrupting scalers/models (§3.4).
"""

from typing import Optional

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

from src.models.ed_triage_audit import VITAL_PLAUSIBILITY_RULES, VitalPlausibilityTransformer


class FoldQuantileWinsorizer(BaseEstimator, TransformerMixin):
    """Clip continuous numeric columns cleanly using quantiles computed strictly on training folds.

    Purpose:
        Provides an sklearn-compatible outlier clippers without test-fold quantile leakage.
    Why:
        Satisfies Operating Rule #3 (fits strictly inside `sklearn.pipeline.Pipeline`).

    Args:
        lower_q: Lower quantile in `[0.0, 0.5)`.
        upper_q: Upper quantile in `(0.5, 1.0]`.

    Returns:
        Clipped array on `transform`.

    Raises:
        ValueError: If `lower_q >= upper_q`.

    Example:
        >>> w = FoldQuantileWinsorizer(0.01, 0.99).fit(np.array([[1.0], [2.0], [100.0]]))
    """

    def __init__(self, lower_q: float = 0.01, upper_q: float = 0.99) -> None:
        if lower_q >= upper_q:
            raise ValueError("lower_q must be strictly less than upper_q.")
        self.lower_q = lower_q
        self.upper_q = upper_q
        self.low_: Optional[np.ndarray] = None
        self.high_: Optional[np.ndarray] = None

    def fit(self, X: np.ndarray, y: Optional[np.ndarray] = None) -> "FoldQuantileWinsorizer":
        arr = np.asarray(X, dtype=float)
        self.low_ = np.nanquantile(arr, self.lower_q, axis=0)
        self.high_ = np.nanquantile(arr, self.upper_q, axis=0)
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        if self.low_ is None or self.high_ is None:
            raise RuntimeError("FoldQuantileWinsorizer must be fitted before transform().")
        arr = np.asarray(X, dtype=float).copy()
        return np.clip(arr, self.low_, self.high_)


__all__ = ["FoldQuantileWinsorizer", "VitalPlausibilityTransformer", "VITAL_PLAUSIBILITY_RULES"]
