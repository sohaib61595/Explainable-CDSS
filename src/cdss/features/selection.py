"""Fold-safe variance/collinearity inspection & filter feature selection (`cdss.features.selection`, L2, §4, P4).

Purpose:
    Detects zero-variance / highly collinear predictors AND provides optional fold-fitted Pearson |r| /
    Mutual Information filter selection (Chadaga 2024) strictly inside training CV folds.
Why:
    Evaluates filter selection fairly as an ablation without test-fold label leakage.
"""

from typing import Dict, List, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_selection import mutual_info_classif

from cdss.seeds import get_global_seed


def find_high_spearman_pairs(df_train: pd.DataFrame, threshold: float = 0.65) -> List[Dict[str, object]]:
    """Compute pairwise Spearman correlation pairs exceeding `threshold` inside a training dataframe."""
    if not 0.0 < threshold <= 1.0:
        raise ValueError(f"Correlation threshold must lie in (0, 1]; got {threshold}.")
    corr = df_train.corr(method="spearman", numeric_only=True)
    cols = list(corr.columns)
    pairs: List[Dict[str, object]] = []
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            val = float(corr.iloc[i, j])
            if np.isfinite(val) and abs(val) >= threshold:
                pairs.append({"feature_a": cols[i], "feature_b": cols[j], "spearman_r": round(val, 4)})
    pairs.sort(key=lambda item: abs(float(str(item["spearman_r"]))), reverse=True)
    return pairs


class FilterFeatureSelector(BaseEstimator, TransformerMixin):
    """Train-fold filter feature selector using Pearson |r| or Mutual Information (Chadaga 2024).

    Args:
        method: `"mutual_info"` or `"pearson"`.
        top_k: Number of top-ranked features to retain when set (or retains `scores >= min_score`).
        min_score: Minimum score threshold when `top_k` is None.
        seed: Deterministic seed for MI k-NN estimation.
    """

    def __init__(
        self,
        method: str = "mutual_info",
        top_k: Optional[int] = None,
        min_score: float = 0.01,
        seed: Optional[int] = None,
    ) -> None:
        if method not in {"mutual_info", "pearson"}:
            raise ValueError(f"Unsupported filter selection method '{method}'.")
        self.method = method
        self.top_k = top_k
        self.min_score = float(min_score)
        self.seed = seed
        self.scores_: Dict[str, float] = {}
        self.selected_columns_: List[str] = []

    def fit(self, X: object, y: Optional[np.ndarray] = None) -> "FilterFeatureSelector":
        if y is None:
            raise ValueError("Supervised filter selector requires target vector y during fit().")
        df = X.copy() if isinstance(X, pd.DataFrame) else pd.DataFrame(np.asarray(X, dtype=float))
        cols = [str(c) for c in df.columns]
        # Safe temporary train-only median fill solely for filter ranking if native-NaN upstream
        X_num = df.fillna(df.median(numeric_only=True)).fillna(0.0).to_numpy(dtype=float)
        y_arr = np.asarray(y, dtype=int)

        if self.method == "mutual_info":
            resolved_seed = get_global_seed() if self.seed is None else int(self.seed)
            raw_scores = mutual_info_classif(X_num, y_arr, random_state=resolved_seed)
        else:
            raw_scores = np.zeros(X_num.shape[1], dtype=float)
            for idx in range(X_num.shape[1]):
                col_v = X_num[:, idx]
                if np.std(col_v) > 1e-12 and np.std(y_arr) > 0:
                    raw_scores[idx] = abs(float(np.corrcoef(col_v, y_arr)[0, 1]))

        self.scores_ = {col: round(float(s), 6) for col, s in zip(cols, raw_scores)}
        ranked = sorted(cols, key=lambda c: self.scores_[c], reverse=True)
        if self.top_k is not None:
            self.selected_columns_ = ranked[: max(1, min(self.top_k, len(ranked)))]
        else:
            chosen = [c for c in cols if self.scores_[c] >= self.min_score]
            self.selected_columns_ = chosen if chosen else ranked[:1]
        return self

    def transform(self, X: object) -> pd.DataFrame:
        if not self.selected_columns_:
            raise RuntimeError("FilterFeatureSelector must be fitted before transform().")
        df = X if isinstance(X, pd.DataFrame) else pd.DataFrame(np.asarray(X, dtype=float))
        return df[self.selected_columns_].copy()

    def get_feature_names_out(self, input_features: Optional[Sequence[str]] = None) -> np.ndarray:
        return np.asarray(self.selected_columns_, dtype=object)


__all__ = ["FilterFeatureSelector", "find_high_spearman_pairs"]
