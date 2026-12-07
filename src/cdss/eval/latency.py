"""CPU inference latency measurement & budget check (`cdss.eval.latency`, Rule #9, §4).

Purpose:
    Measures single-patient CPU prediction runtime in milliseconds against `configs/global.yaml` budget.
Why:
    Validates Occam's-razor commodity hardware speed claim (`< 250 ms` per patient without GPUs).
"""

import time
from typing import Any, Dict


from cdss.config import get_global_config


def measure_cpu_inference_latency_ms(pipeline: Any, X_sample: Any, n_runs: int = 10) -> Dict[str, Any]:
    """Benchmark average CPU inference time per sample in milliseconds against YAML latency budget.

    Purpose:
        Deterministically times `pipeline.predict_proba` across warm-up and repeated runs.
    Why:
        Proves sub-millisecond/low-latency commodity CPU deployment viability (`L1`, Rule #9).

    Args:
        pipeline: Fitted estimator/pipeline exposing `predict_proba`.
        X_sample: Input sample batch (`pd.DataFrame` or `np.ndarray`).
        n_runs: Number of timed repetitions (`>= 1`).

    Returns:
        Dictionary with `mean_ms_per_patient`, `budget_ms`, and `within_budget` boolean.

    Raises:
        ValueError: If `n_runs < 1` or `X_sample` is empty.

    Example:
        >>> # stats = measure_cpu_inference_latency_ms(pipe, X.iloc[:5])
        >>> pass
    """
    if n_runs < 1 or len(X_sample) < 1:
        raise ValueError("n_runs >= 1 and non-empty X_sample are required.")
    _ = pipeline.predict_proba(X_sample)  # warm-up
    t0 = time.perf_counter()
    for _ in range(n_runs):
        _ = pipeline.predict_proba(X_sample)
    elapsed_ms = ((time.perf_counter() - t0) * 1000.0) / (n_runs * max(1, len(X_sample)))
    budget = float(get_global_config()["performance"]["max_inference_latency_ms_per_patient"])
    return {
        "mean_ms_per_patient": round(float(elapsed_ms), 4),
        "budget_ms": budget,
        "within_budget": bool(elapsed_ms <= budget),
    }
