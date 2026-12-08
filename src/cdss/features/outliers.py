"""Physiological plausibility & fold-fitted winsorizers (`cdss.features.outliers`, §3.4, §4, P4).

Purpose:
    Provides leak-free per-column `IQRWinsorizer` (k = 1.5 default with clinically meaningful
    disabled columns), `FoldQuantileWinsorizer`, and ED unit normalization (°C -> °F).
Why:
    Prevents impossible or extreme noisy physiological values from skewing linear/MLP scalers while
    respecting domain exclusions (e.g., `creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`).
"""

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from src.models.ed_triage_audit import VITAL_PLAUSIBILITY_RULES, VitalPlausibilityTransformer


class FoldQuantileWinsorizer(BaseEstimator, TransformerMixin):
    """Clip continuous numeric columns using quantiles computed strictly on training folds."""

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


class IQRWinsorizer(BaseEstimator, TransformerMixin):
    """Per-column Tukey IQR winsorizer fitted strictly on training folds (§6 P4.b).

    Purpose:
        Computes `[Q1 - k * IQR, Q3 + k * IQR]` on each enabled continuous column in training folds
        and skips binary flags (`<= 2` unique finite values) plus explicitly disabled columns where
        clinical extremes carry signal (`creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`).
    Why:
        Records an explicit audit log (`decision_log_`) per feature so outlier policies remain auditable.

    Args:
        k: Tukey IQR multiplier (`1.5` default).
        disabled_columns: Column names excluded from clipping where extreme highs are meaningful.
    """

    def __init__(
        self,
        k: float = 1.5,
        disabled_columns: Optional[Sequence[str]] = None,
    ) -> None:
        if k <= 0.0:
            raise ValueError(f"IQR multiplier k must be strictly positive; got {k}.")
        self.k = float(k)
        self.disabled_columns = list(disabled_columns) if disabled_columns is not None else []
        self.bounds_: Dict[str, Tuple[float, float]] = {}
        self.decision_log_: Dict[str, Dict[str, object]] = {}
        self.columns_: List[str] = []

    def fit(self, X: object, y: Optional[np.ndarray] = None) -> "IQRWinsorizer":
        df = X.copy() if isinstance(X, pd.DataFrame) else pd.DataFrame(np.asarray(X, dtype=float))
        self.columns_ = [str(c) for c in df.columns]
        disabled_lower = {str(c).lower() for c in self.disabled_columns}
        self.bounds_ = {}
        self.decision_log_ = {}

        for col in self.columns_:
            if col.endswith("_was_missing"):
                self.decision_log_[col] = {"action": "skipped_missingness_indicator"}
                continue
            if col.lower() in disabled_lower:
                self.decision_log_[col] = {"action": "disabled_clinically_meaningful_extremes"}
                continue
            vals = pd.to_numeric(df[col], errors="coerce").dropna().to_numpy(dtype=float)
            if len(vals) < 4 or len(np.unique(vals)) <= 2:
                self.decision_log_[col] = {"action": "skipped_binary_or_sparse"}
                continue
            q1 = float(np.percentile(vals, 25))
            q3 = float(np.percentile(vals, 75))
            iqr = q3 - q1
            if iqr <= 1e-12:
                self.decision_log_[col] = {"action": "skipped_zero_iqr", "q1": q1, "q3": q3}
                continue
            low = q1 - self.k * iqr
            high = q3 + self.k * iqr
            self.bounds_[col] = (low, high)
            self.decision_log_[col] = {
                "action": "clipped",
                "k": self.k,
                "lower_bound": round(low, 4),
                "upper_bound": round(high, 4),
            }
        return self

    def transform(self, X: object) -> pd.DataFrame:
        if not self.columns_:
            raise RuntimeError("IQRWinsorizer must be fitted before transform().")
        if isinstance(X, pd.DataFrame):
            df = X.copy()
        else:
            df = pd.DataFrame(np.asarray(X, dtype=float), columns=self.columns_)
        for col, (low, high) in self.bounds_.items():
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").clip(lower=low, upper=high)
        return df

    def get_feature_names_out(self, input_features: Optional[Sequence[str]] = None) -> np.ndarray:
        return np.asarray(self.columns_, dtype=object)


__all__ = [
    "FoldQuantileWinsorizer",
    "IQRWinsorizer",
    "VitalPlausibilityTransformer",
    "VITAL_PLAUSIBILITY_RULES",
]
