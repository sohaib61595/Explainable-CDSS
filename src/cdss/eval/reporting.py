"""Structured metric JSON reporting & CSV summary table exporter (`cdss.eval.reporting`, §4).

Purpose:
    Generates Markdown/CSV summary tables directly from verified JSON artifacts in `reports/metrics/`.
Why:
    Eliminates manual transcription errors between code outputs and markdown documentation (`Rule #1`).
"""

import json
from pathlib import Path
from typing import Dict

import pandas as pd

from cdss.config import PROJECT_ROOT


def export_summary_metrics_csv(
    out_path: Path = PROJECT_ROOT / "reports" / "tables" / "model_summary.csv",
) -> Path:
    """Read `reports/metrics/all_models_summary.json` and save a flat CSV summary table.

    Purpose:
        Populates `reports/tables/model_summary.csv` deterministically from real executed metrics.
    Why:
        Maintains reproducible tabular artifacts (`§4 reports/tables/`) without hand-edited values.

    Args:
        out_path: Destination CSV path under `reports/tables/`.

    Returns:
        Path to written CSV file.

    Raises:
        FileNotFoundError: If `all_models_summary.json` is missing.

    Example:
        >>> # path = export_summary_metrics_csv()
        >>> pass
    """
    src_json = PROJECT_ROOT / "reports" / "metrics" / "all_models_summary.json"
    if not src_json.exists():
        raise FileNotFoundError(f"Missing summary metrics artifact: {src_json}")
    data: Dict[str, dict] = json.loads(src_json.read_text(encoding="utf-8"))
    rows = []
    for tid, entry in data.items():
        m = entry["metrics"]
        rows.append(
            {
                "disease_id": tid,
                "model_family": entry["selected_model_family"],
                "synthetic_tag": "SYNTHETIC" if tid == "triage_acuity" else "REAL",
                "n_samples": m["n_samples"],
                "roc_auc": m["roc_auc"],
                "brier_score": m["brier_score"],
                "ece": m["ece"],
                "accuracy": m["accuracy"],
                "latency_ms": m["inference_latency_ms_per_patient"],
            }
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out_path, index=False)
    return out_path
