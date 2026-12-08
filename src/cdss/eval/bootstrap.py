"""Non-parametric percentile bootstrap confidence intervals (`cdss.eval.bootstrap`, Rule #4, §4, P6).

Purpose:
    Provides percentile bootstrap CIs (`B` configurable, default `2000` in P5/P6) over binary metrics.
"""

from typing import Callable, Dict, Optional

import numpy as np

from cdss.seeds import get_global_seed
from src.models.evaluate import bootstrap_metric_ci


def bootstrap_percentile_ci(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    metric_fn: Callable[[np.ndarray, np.ndarray], float],
    n_boot: int = 2000,
    ci_level: float = 0.95,
    seed: Optional[int] = None,
) -> Dict[str, float]:
    """Compute point estimate + percentile bootstrap confidence interval cleanly."""
    resolved_seed = get_global_seed() if seed is None else int(seed)
    y_arr = np.asarray(y_true, dtype=int)
    p_arr = np.asarray(y_prob, dtype=float)
    point = float(metric_fn(y_arr, p_arr))

    rng = np.random.RandomState(resolved_seed)
    n = len(y_arr)
    scores = []
    for _ in range(int(n_boot)):
        idx = rng.randint(0, n, n)
        if len(np.unique(y_arr[idx])) < 2:
            continue
        scores.append(float(metric_fn(y_arr[idx], p_arr[idx])))

    if not scores:
        return {"estimate": round(point, 4), "ci_low": round(point, 4), "ci_high": round(point, 4)}

    alpha = (1.0 - ci_level) / 2.0
    return {
        "estimate": round(point, 4),
        "ci_low": round(float(np.percentile(scores, alpha * 100.0)), 4),
        "ci_high": round(float(np.percentile(scores, (1.0 - alpha) * 100.0)), 4),
    }


__all__ = ["bootstrap_metric_ci", "bootstrap_percentile_ci"]
