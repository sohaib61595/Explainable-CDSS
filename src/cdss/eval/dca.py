"""Decision-Curve Analysis (DCA) Net Benefit over disease-specific threshold ranges (`cdss.eval.dca`, L4, P6).

Purpose:
    Evaluates model Net Benefit against Treat-All and Treat-None reference strategies across either global
    or dataset-specific clinically sensible ranges documented in YAML configs.
"""

from typing import Any, Dict

import numpy as np

from cdss.config import get_dataset_config
from src.models.calibration_and_dca import compute_decision_curve


def evaluate_clinical_utility_dca(
    y_true: np.ndarray, y_prob: np.ndarray, dataset_key: str, n_points: int = 9
) -> Dict[str, Any]:
    """Compute DCA net benefit over the dataset YAML's `dca_clinical_range` with explicit rationale."""
    ds_cfg = get_dataset_config(dataset_key)
    rng_cfg = ds_cfg.get("dca_clinical_range", {})
    low = float(rng_cfg.get("min_threshold", 0.10))
    high = float(rng_cfg.get("max_threshold", 0.50))
    rationale = str(rng_cfg.get("rationale", "Clinically sensible primary-care decision band."))
    grid = [round(float(x), 4) for x in np.linspace(low, high, n_points)]
    res = compute_decision_curve(y_true, y_prob, thresholds=grid)
    res["clinical_range"] = {"min": low, "max": high, "rationale": rationale}
    return res


__all__ = ["compute_decision_curve", "evaluate_clinical_utility_dca"]
