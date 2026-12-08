"""CPU inference, TreeSHAP & narrative latency benchmarking (`cdss.eval.latency`, Rule #9, §4, P7).

Purpose:
    Measures both raw prediction latency AND full P7 end-to-end single-patient Prediction + TreeSHAP
    (`check_additivity=False` hot path vs separate verified additivity) + Narrative timing across 1,000
    patients (`p50`, `p95`, `p99`, mean) against the 50 ms proposal budget.
"""

import time
from typing import Any, Dict, Sequence

import numpy as np
import shap

from cdss.config import get_global_config
from cdss.explain.narrative import generate_bilingual_narrative
from cdss.explain.shap_engine import format_local_top_k_table


def measure_cpu_inference_latency_ms(pipeline: Any, X_sample: Any, n_runs: int = 10) -> Dict[str, Any]:
    """Benchmark average CPU inference time per sample in milliseconds against YAML latency budget."""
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


def benchmark_p7_end_to_end_latency(
    pipeline: Any,
    X_eval: Any,
    feature_names: Sequence[str],
    n_patients: int = 1000,
) -> Dict[str, Any]:
    """Benchmark 1,000 sequential single-patient Prediction + TreeSHAP + Narrative latency on CPU."""
    if len(X_eval) == 0:
        raise ValueError("Non-empty X_eval required for P7 latency benchmarking.")

    upstream = pipeline[:-1]
    clf = pipeline.named_steps["classifier"]
    explainer = shap.TreeExplainer(clf, feature_perturbation="tree_path_dependent")
    budget_ms = float(get_global_config()["performance"]["max_inference_latency_ms_per_patient"])

    # Warm-up 1 row cleanly
    sample0 = X_eval.iloc[0:1] if hasattr(X_eval, "iloc") else X_eval[0:1]
    xt0 = np.asarray(upstream.transform(sample0), dtype=float)
    _ = clf.predict_proba(xt0)
    _ = explainer.shap_values(xt0, check_additivity=False)

    pred_times, shap_times, narr_times, total_times = [], [], [], []
    n_rows = len(X_eval)
    for i in range(n_patients):
        idx = i % n_rows
        row_in = X_eval.iloc[idx : idx + 1] if hasattr(X_eval, "iloc") else X_eval[idx : idx + 1]
        t0 = time.perf_counter()
        xt = np.asarray(upstream.transform(row_in), dtype=float)
        prob = float(clf.predict_proba(xt)[0, 1])
        t1 = time.perf_counter()
        # check_additivity=False in hot loop; exact additivity asserted separately in P7 audit & tests
        raw_sv = explainer.shap_values(xt, check_additivity=False)
        sv_arr = np.asarray(raw_sv[1] if isinstance(raw_sv, list) else raw_sv, dtype=float)
        sv_1d = sv_arr[0, :, 1] if sv_arr.ndim == 3 else sv_arr[0]
        t2 = time.perf_counter()
        tbl = format_local_top_k_table(xt[0], sv_1d, sv_1d * 0.1, feature_names, top_k=5)
        _ = generate_bilingual_narrative(tbl["top_k_table"], prob)
        t3 = time.perf_counter()

        pred_times.append((t1 - t0) * 1000.0)
        shap_times.append((t2 - t1) * 1000.0)
        narr_times.append((t3 - t2) * 1000.0)
        total_times.append((t3 - t0) * 1000.0)

    return {
        "n_patients_benchmarked": int(n_patients),
        "budget_ms": budget_ms,
        "p50_total_ms": round(float(np.percentile(total_times, 50)), 4),
        "p95_total_ms": round(float(np.percentile(total_times, 95)), 4),
        "p99_total_ms": round(float(np.percentile(total_times, 99)), 4),
        "mean_total_ms": round(float(np.mean(total_times)), 4),
        "breakdown_mean_ms": {
            "preprocess_plus_predict": round(float(np.mean(pred_times)), 4),
            "treeshap_hot_path": round(float(np.mean(shap_times)), 4),
            "deterministic_narrative": round(float(np.mean(narr_times)), 4),
        },
        "p95_within_budget_50ms": bool(float(np.percentile(total_times, 95)) <= budget_ms),
    }


__all__ = ["benchmark_p7_end_to_end_latency", "measure_cpu_inference_latency_ms"]
