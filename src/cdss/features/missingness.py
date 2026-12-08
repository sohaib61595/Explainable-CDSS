"""Train-fold missingness filter & missingness-indicator utilities (`cdss.features.missingness`, L3, §4, P4).

Purpose:
    Provides train-fold-only `<col>_was_missing` indicator expansion and Li-2025 low-missingness filtering.
Why:
    Decisions about which columns earn missingness indicators or exceed missingness thresholds must depend
    solely on training folds so test-fold missingness never leaks cohort composition.
"""

from typing import List, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from src.data.missingness import MissingnessThresholdFilter, PLAUSIBILITY_RANGES


def _to_dataframe(X: object, columns: Optional[Sequence[str]] = None) -> pd.DataFrame:
    if isinstance(X, pd.DataFrame):
        return X.copy()
    arr = np.asarray(X, dtype=float)
    names = list(columns) if columns is not None else [f"f{i}" for i in range(arr.shape[1])]
    return pd.DataFrame(arr, columns=names)


class FoldMissingnessIndicator(BaseEstimator, TransformerMixin):
    """Append `<col>_was_missing` binary indicators for columns with train missingness > `threshold`.

    Purpose:
        Captures informative clinical test-non-ordering patterns (e.g., CKD lab missingness) safely.
    Why:
        The indicator column set (`indicator_cols_`) is frozen during `fit` on training data only (§6 P4.a).

    Args:
        threshold: Minimum training missingness fraction strictly exceeded (`missing_frac > threshold`).
    """

    def __init__(self, threshold: float = 0.05) -> None:
        self.threshold = float(threshold)
        self.input_columns_: List[str] = []
        self.indicator_columns_: List[str] = []
        self.train_missing_rates_: dict[str, float] = {}

    def fit(self, X: object, y: Optional[np.ndarray] = None) -> "FoldMissingnessIndicator":
        df = _to_dataframe(X)
        self.input_columns_ = list(df.columns)
        rates = df.isna().mean(axis=0)
        self.train_missing_rates_ = {str(col): round(float(rates[col]), 6) for col in df.columns}
        self.indicator_columns_ = [str(col) for col in df.columns if float(rates[col]) > self.threshold]
        return self

    def transform(self, X: object) -> pd.DataFrame:
        if not self.input_columns_:
            raise RuntimeError("FoldMissingnessIndicator must be fitted before transform().")
        df = _to_dataframe(X, self.input_columns_)
        out = df[self.input_columns_].copy()
        for col in self.indicator_columns_:
            out[f"{col}_was_missing"] = df[col].isna().astype(float)
        return out

    def get_feature_names_out(self, input_features: Optional[Sequence[str]] = None) -> np.ndarray:
        cols = list(self.input_columns_) + [f"{c}_was_missing" for c in self.indicator_columns_]
        return np.asarray(cols, dtype=object)


class LiLowMissingnessFilter(BaseEstimator, TransformerMixin):
    """DataFrame-preserving missingness filter dropping base columns above `max_missing_fraction`.

    Purpose:
        Implements Li (2025) low-missingness variable pruning cleanly inside CV folds (§6 P4).
    Why:
        Retains `<col>_was_missing` indicator flags if already added while dropping high-missingness raw labs.
    """

    def __init__(self, max_missing_fraction: float = 0.25, preserve_indicators: bool = True) -> None:
        self.max_missing_fraction = float(max_missing_fraction)
        self.preserve_indicators = bool(preserve_indicators)
        self.kept_columns_: List[str] = []
        self.dropped_columns_: List[str] = []

    def fit(self, X: object, y: Optional[np.ndarray] = None) -> "LiLowMissingnessFilter":
        df = _to_dataframe(X)
        kept: List[str] = []
        dropped: List[str] = []
        for col in df.columns:
            col_name = str(col)
            if self.preserve_indicators and col_name.endswith("_was_missing"):
                kept.append(col_name)
                continue
            miss_rate = float(df[col].isna().mean())
            if miss_rate <= self.max_missing_fraction:
                kept.append(col_name)
            else:
                dropped.append(col_name)
        if not kept and len(df.columns) > 0:
            best_col = str(df.isna().mean().idxmin())
            kept = [best_col]
            dropped = [str(c) for c in df.columns if str(c) != best_col]
        self.kept_columns_ = kept
        self.dropped_columns_ = dropped
        return self

    def transform(self, X: object) -> pd.DataFrame:
        if not self.kept_columns_:
            raise RuntimeError("LiLowMissingnessFilter must be fitted before transform().")
        df = _to_dataframe(X)
        return df[self.kept_columns_].copy()

    def get_feature_names_out(self, input_features: Optional[Sequence[str]] = None) -> np.ndarray:
        return np.asarray(self.kept_columns_, dtype=object)


__all__ = [
    "FoldMissingnessIndicator",
    "LiLowMissingnessFilter",
    "MissingnessThresholdFilter",
    "PLAUSIBILITY_RANGES",
]
