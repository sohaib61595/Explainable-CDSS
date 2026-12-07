"""Chronic Kidney Disease (UCI #336, Apollo Tamil Nadu, India) adapter (`cdss.data.adapters`, §3.3, §4).

Purpose:
    Instantiates the Apollo Hospitals CKD adapter with deterministic token sanitization.
Why:
    Handles `\\tno`/`ckd\\t` strings, tracks >25% null predictors (`rbc`, `rbcc`, `wbcc`), and forbids
    fabricating missing biological `sex` for CKD-EPI eGFR (`D-011`).
"""

from pathlib import Path
from typing import Optional

from cdss.config import CONFIGS_DIR, PROJECT_ROOT
from src.core.adapter import ConfigDrivenDiseaseAdapter


def get_ckd_adapter(base_dir: Optional[Path] = None) -> ConfigDrivenDiseaseAdapter:
    """Return configured adapter for `ckd` (`configs/datasets/ckd.yaml`).

    Purpose:
        Loads cleaned predictor dataframe and Pandera schema constraints for CKD.
    Why:
        Keeps L3 missingness filtering strictly inside fold-fitted sklearn pipelines.

    Args:
        base_dir: Optional project root directory override.

    Returns:
        Configured `ConfigDrivenDiseaseAdapter` for CKD.

    Raises:
        FileNotFoundError: If YAML config or raw dataset is absent.

    Example:
        >>> adapter = get_ckd_adapter()
    """
    root = PROJECT_ROOT if base_dir is None else base_dir
    cfg = (
        root / "configs" / "datasets" / "ckd.yaml"
        if base_dir is not None
        else CONFIGS_DIR / "datasets" / "ckd.yaml"
    )
    return ConfigDrivenDiseaseAdapter(str(cfg), base_dir=str(root))
