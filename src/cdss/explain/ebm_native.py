"""Glassbox Explainable Boosting Machine (EBM) native builder & ranker (`cdss.explain.ebm_native`, L2, §4, P7).

Purpose:
    Provides labeled-DataFrame EBM fitting and exact additive global/local contribution extraction.
"""

from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from interpret.glassbox import ExplainableBoostingClassifier

from cdss.models.baselines import build_baseline_estimator


def fit_labeled_ebm(
    X_train: np.ndarray, y_train: np.ndarray, feature_names: List[str]
) -> ExplainableBoostingClassifier:
    """Fit an EBM classifier strictly on a labeled DataFrame so global terms align to feature names."""
    if X_train.shape[1] != len(feature_names):
        raise ValueError(f"X_train has {X_train.shape[1]} cols; expected {len(feature_names)}.")
    df_named = pd.DataFrame(X_train, columns=feature_names)
    clf = build_baseline_estimator("ebm")
    clf.fit(df_named, y_train)
    return clf


def extract_ebm_global_and_local(
    ebm: ExplainableBoostingClassifier, X_eval: np.ndarray, feature_names: Sequence[str]
) -> Tuple[Dict[str, float], np.ndarray]:
    """Extract EBM global additive term importances and per-sample local signed term scores."""
    names = [str(f) for f in feature_names]
    df_ev = (
        X_eval
        if isinstance(X_eval, pd.DataFrame)
        else pd.DataFrame(np.asarray(X_eval, dtype=float), columns=names)
    )

    g_exp = ebm.explain_global().data()
    g_map = {
        str(n): round(float(s), 4)
        for n, s in zip(g_exp.get("names", []), g_exp.get("scores", []))
        if str(n) in names
    }

    local_exp = ebm.explain_local(df_ev)
    local_mat = np.zeros((len(df_ev), len(names)), dtype=float)
    name_to_idx = {n: i for i, n in enumerate(names)}
    for r_i in range(len(df_ev)):
        d = local_exp.data(r_i)
        for t_name, score in zip(d.get("names", []), d.get("scores", [])):
            if str(t_name) in name_to_idx:
                local_mat[r_i, name_to_idx[str(t_name)]] = float(score)
    return g_map, local_mat


__all__ = ["extract_ebm_global_and_local", "fit_labeled_ebm"]
