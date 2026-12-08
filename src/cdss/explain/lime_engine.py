"""Offline LIME & 20-repeat sampling stability cross-check (`cdss.explain.lime_engine`, L2, §4, P7).

Purpose:
    Provides LIME tabular explanation cross-checks with fixed seeds, dense neighborhood sampling,
    and explicit measurement of weight standard deviation across 20 repeated LIME runs on an instance.
Why:
    Ortigossa (2024) notes LIME's local surrogate sampling introduces perturbation variance unlike exact TreeSHAP.
"""

from typing import Any, Callable, Dict, Sequence

from lime.lime_tabular import LimeTabularExplainer
import numpy as np

from src.models.explain import _top_k_jaccard, cross_check_explainers


def explain_instance_lime_with_stability(
    predict_proba_fn: Callable[[np.ndarray], np.ndarray],
    X_train: np.ndarray,
    x_instance: np.ndarray,
    feature_names: Sequence[str],
    num_samples: int = 1500,
    n_repeats: int = 20,
    seed: int = 42,
) -> Dict[str, Any]:
    """Run LIME across `n_repeats` seeded perturbations to report mean weights & weight std stability."""
    X_tr = np.asarray(X_train, dtype=float)
    x_row = np.asarray(x_instance, dtype=float).ravel()
    names = [str(f) for f in feature_names]
    n_feats = len(names)
    weights_mat = np.zeros((n_repeats, n_feats), dtype=float)
    top3_orders = []

    for rep in range(n_repeats):
        lime_exp = LimeTabularExplainer(
            training_data=X_tr,
            feature_names=names,
            class_names=["Negative", "Positive"],
            mode="classification",
            discretize_continuous=True,
            random_state=seed + rep,
        )
        exp = lime_exp.explain_instance(
            x_row,
            predict_proba_fn,
            num_features=n_feats,
            num_samples=num_samples,
        )
        local_map = dict(exp.local_exp[1])
        vec = np.array([float(local_map.get(i, 0.0)) for i in range(n_feats)], dtype=float)
        weights_mat[rep] = vec
        top3_orders.append([names[idx] for idx in np.argsort(-np.abs(vec))])

    mean_w = np.mean(weights_mat, axis=0)
    std_w = np.std(weights_mat, axis=0, ddof=1) if n_repeats > 1 else np.zeros(n_feats)
    jaccards = [_top_k_jaccard(top3_orders[0], top3_orders[r], k=3) for r in range(1, len(top3_orders))]

    return {
        "n_repeats": int(n_repeats),
        "num_samples": int(num_samples),
        "mean_weights": {names[i]: round(float(mean_w[i]), 5) for i in range(n_feats)},
        "std_weights_across_repeats": {names[i]: round(float(std_w[i]), 5) for i in range(n_feats)},
        "mean_weight_std": round(float(np.mean(std_w)), 5),
        "max_weight_std": round(float(np.max(std_w)), 5),
        "top3_repeat_jaccard_mean": round(float(np.mean(jaccards)) if jaccards else 1.0, 4),
    }


__all__ = ["cross_check_explainers", "explain_instance_lime_with_stability"]
