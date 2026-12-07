"""Early-Stage Diabetes (UCI #529, Sylhet, Bangladesh) adapter (`cdss.data.adapters`, §3.2, §4).

Purpose:
    Instantiates the Sylhet diabetes symptom cohort adapter and prior-shift constants.
Why:
    Encapsulates §3.2 hospital sample enrichment (`61.54%` positive) and duplicate auditing (`D-009`).
"""

from pathlib import Path
from typing import Optional

from cdss.config import CONFIGS_DIR, PROJECT_ROOT
from src.core.adapter import ConfigDrivenDiseaseAdapter

HOSPITAL_TRAIN_PREVALENCE: float = 320.0 / 520.0


def get_diabetes_early_adapter(base_dir: Optional[Path] = None) -> ConfigDrivenDiseaseAdapter:
    """Return configured adapter for `diabetes_early` (`configs/datasets/diabetes_early.yaml`).

    Purpose:
        Provides reproducible feature loading and Pandera validation for Sylhet diabetes screening.
    Why:
        Enforces §2.2 plug-in metadata and §3.2 schema checks without hardcoded file paths.

    Args:
        base_dir: Optional project root directory override.

    Returns:
        Configured `ConfigDrivenDiseaseAdapter` for Early Diabetes.

    Raises:
        FileNotFoundError: If YAML config or raw dataset is absent.

    Example:
        >>> adapter = get_diabetes_early_adapter()
    """
    root = PROJECT_ROOT if base_dir is None else base_dir
    cfg = (
        root / "configs" / "datasets" / "diabetes_early.yaml"
        if base_dir is not None
        else CONFIGS_DIR / "datasets" / "diabetes_early.yaml"
    )
    return ConfigDrivenDiseaseAdapter(str(cfg), base_dir=str(root))
