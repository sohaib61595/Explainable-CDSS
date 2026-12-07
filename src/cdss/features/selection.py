"""Fold-safe variance/collinearity feature inspector (`cdss.features.selection`, L2, §4).

Purpose:
    Detects zero-variance and highly collinear predictor pairs (`|r| >= threshold`) on training folds.
Why:
    Supports L2 Spearman correlation auditing (`Ortigossa 2024`) prior to SHAP/LIME interpretation.
"""

from typing import Dict, List

import numpy as np
import pandas as pd


def find_high_spearman_pairs(df_train: pd.DataFrame, threshold: float = 0.65) -> List[Dict[str, object]]:
    """Compute pairwise Spearman correlation pairs exceeding `threshold` inside a training dataframe.

    Purpose:
        Identifies collinear clinical markers (`hemo`–`pcv`, `sbp`–`dbp`) so explainers warn about independence assumptions.
    Why:
        Traces directly to L2 (Ortigossa 2024; Chadaga 2024).

    Args:
        df_train: Numeric predictor dataframe from a training split.
        threshold: Minimum absolute Spearman rho to report.

    Returns:
        Sorted list of collinear feature-pair dictionaries with `feature_a`, `feature_b`, and `spearman_r`.

    Raises:
        ValueError: If `threshold` is outside `(0, 1]`.

    Example:
        >>> pairs = find_high_spearman_pairs(pd.DataFrame({"a": [1,2,3], "b": [2,4,6]}), threshold=0.65)
    """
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
