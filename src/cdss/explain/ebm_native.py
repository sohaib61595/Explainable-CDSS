"""Glassbox Explainable Boosting Machine (EBM) native builder & ranker (`cdss.explain.ebm_native`, L2, §4).

Purpose:
    Provides labeled-DataFrame EBM fitting and exact additive feature-importance extraction.
Why:
    Fixes unlabeled ndarray naming traps and serves glassbox cross-check (`L2`, §2.3).
"""

from typing import List

import numpy as np
import pandas as pd
from interpret.glassbox import ExplainableBoostingClassifier

from cdss.models.baselines import build_baseline_estimator


def fit_labeled_ebm(
    X_train: np.ndarray, y_train: np.ndarray, feature_names: List[str]
) -> ExplainableBoostingClassifier:
    """Fit an EBM classifier strictly on a labeled DataFrame so global terms align to feature names.

    Purpose:
        Guarantees `explain_global()` yields named clinical predictors instead of `feature_0000`.
    Why:
        Documents and enforces the column-alignment fix recorded in `00_execution_and_runtime_log.md`.

    Args:
        X_train: Numeric feature matrix `(n_samples, n_features)`.
        y_train: Binary target vector `(n_samples,)`.
        feature_names: Exact feature names matching columns of `X_train`.

    Returns:
        Fitted `ExplainableBoostingClassifier`.

    Raises:
        ValueError: If column count disagrees with `feature_names`.

    Example:
        >>> # ebm = fit_labeled_ebm(X_tr, y_tr, ["a", "b"])
        >>> pass
    """
    if X_train.shape[1] != len(feature_names):
        raise ValueError(f"X_train has {X_train.shape[1]} cols; expected {len(feature_names)}.")
    df_named = pd.DataFrame(X_train, columns=feature_names)
    clf = build_baseline_estimator("ebm")
    clf.fit(df_named, y_train)
    return clf
