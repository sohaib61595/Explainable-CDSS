"""Heart Failure (UCI #519, Faisalabad, Pakistan) adapter under `cdss.data.adapters` (§3.1, §4).

Purpose:
    Instantiates the leakage-free Heart Failure adapter excluding temporal follow-up `time`.
Why:
    Enforces §3.1 trap exclusion (`time`) and records `D-001`/`D-002` expectations.
"""

from pathlib import Path
from typing import Optional

from cdss.config import CONFIGS_DIR, PROJECT_ROOT
from src.core.adapter import ConfigDrivenDiseaseAdapter


def get_heart_failure_adapter(base_dir: Optional[Path] = None) -> ConfigDrivenDiseaseAdapter:
    """Return configured adapter for `heart_failure` (`configs/datasets/heart_failure.yaml`).

    Purpose:
        Provides ready-to-use cohort loading, schema validation, and leakage deny-list enforcement.
    Why:
        Isolates `time` column before training so deployable models avoid `+0.1170` AUC leak (§3.1).

    Args:
        base_dir: Optional project root directory override.

    Returns:
        Configured `ConfigDrivenDiseaseAdapter` for Pakistan Heart Failure.

    Raises:
        FileNotFoundError: If config or raw CSV path is missing.

    Example:
        >>> adapter = get_heart_failure_adapter()
    """
    root = PROJECT_ROOT if base_dir is None else base_dir
    cfg = (
        root / "configs" / "datasets" / "heart_failure.yaml"
        if base_dir is not None
        else CONFIGS_DIR / "datasets" / "heart_failure.yaml"
    )
    return ConfigDrivenDiseaseAdapter(str(cfg), base_dir=str(root))
