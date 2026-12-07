"""Structured Model Card metadata builder (`cdss.governance.model_card`, L8, §4).

Purpose:
    Builds machine-readable model card dicts tied directly to `reports/metrics/*.json`.
Why:
    Prevents metric fabrication by reading live CV, Brier, ECE, and fairness summaries (`Rule #1`).
"""

import json
from typing import Any, Dict

from cdss.config import PROJECT_ROOT


def build_model_card_summary() -> Dict[str, Any]:
    """Assemble live summary metrics across all diseases from `reports/metrics/all_models_summary.json`.

    Purpose:
        Provides programmatic access to verified model metrics and regulatory caveats.
    Why:
        Ensures documentation and UI care labels never diverge from executed metrics JSONs.

    Args:
        None.

    Returns:
        Dictionary mapping disease keys to verified summary artifacts plus disclaimer.

    Raises:
        FileNotFoundError: If `reports/metrics/all_models_summary.json` is absent.

    Example:
        >>> card = build_model_card_summary()
    """
    path = PROJECT_ROOT / "reports" / "metrics" / "all_models_summary.json"
    if not path.exists():
        raise FileNotFoundError(f"Summary metrics JSON not found: {path}")
    summary = json.loads(path.read_text(encoding="utf-8"))
    return {
        "version": (PROJECT_ROOT / "docs" / "VERSION").read_text(encoding="utf-8").strip(),
        "regulatory_status": "RESEARCH PROTOTYPE ONLY — NOT A CERTIFIED MEDICAL DEVICE (§9)",
        "models": summary,
    }
