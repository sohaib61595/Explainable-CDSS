"""Auto-discovery dataset registry & canonical `load(key)` helper (`cdss.data.registry`, §2.2, §6 P2).

Purpose:
    Loads registered dataset adapters and returns schema-validated canonical DataFrames + FeatureSpecs.
Why:
    Satisfies §6 P2 acceptance (`cdss.data.registry.load("ckd")`) with zero unhandled exceptions.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from cdss.config import CONFIGS_DIR, PROJECT_ROOT
from cdss.data.schema import FeatureSpec, build_feature_specs, validate_against_adapter
from src.core.adapter import ConfigDrivenDiseaseAdapter

CANONICAL_ALIAS_MAP: Dict[str, str] = {
    "heart_failure": "pakistan_heart_failure",
    "diabetes_early": "early_stage_diabetes",
    "ckd": "chronic_kidney_disease",
    "ed_triage": "triage_acuity",
}


def load_registered_adapters(
    use_canonical_dir: bool = True, base_dir: Optional[Path] = None
) -> Dict[str, ConfigDrivenDiseaseAdapter]:
    """Load all dataset YAML specifications into configured `DatasetAdapter` objects.

    Purpose:
        Discovers and instantiates every disease adapter automatically.
    Why:
        Enforces plug-in modularity (§2.2) across `heart_failure`, `diabetes_early`, `ckd`, and `ed_triage`.

    Args:
        use_canonical_dir: When `True`, scans `configs/datasets/`; else `configs/diseases/`.
        base_dir: Optional repository root directory override.

    Returns:
        Dictionary keyed by canonical `disease_id`.

    Raises:
        FileNotFoundError: If the target configs directory does not exist.

    Example:
        >>> adapters = load_registered_adapters()
    """
    root = PROJECT_ROOT if base_dir is None else base_dir
    cfg_sub = "datasets" if use_canonical_dir else "diseases"
    target_dir = root / "configs" / cfg_sub if base_dir is not None else CONFIGS_DIR / cfg_sub
    if not target_dir.exists():
        raise FileNotFoundError(f"Adapter config directory not found: {target_dir}")

    loaded: Dict[str, ConfigDrivenDiseaseAdapter] = {}
    for yml_path in sorted(target_dir.glob("*.yaml")):
        adapter = ConfigDrivenDiseaseAdapter(str(yml_path), base_dir=str(root))
        loaded[adapter.disease_id] = adapter
    return loaded


def load(
    dataset_key: str, base_dir: Optional[Path] = None
) -> Tuple[pd.DataFrame, np.ndarray, List[FeatureSpec]]:
    """Load, clean, Pandera-validate, and return `(X_canonical, y, feature_specs)` by dataset key (§6 P2).

    Purpose:
        Single canonical entry point supporting both short YAML keys (`"ckd"`, `"heart_failure"`)
        and internal task keys (`"chronic_kidney_disease"`, `"pakistan_heart_failure"`).
    Why:
        Implements P2 acceptance gate (`cdss.data.registry.load("ckd")`).

    Args:
        dataset_key: Dataset identifier string.
        base_dir: Optional project root override.

    Returns:
        Tuple of `(validated_features_df, binary_target_array, feature_specs)`.

    Raises:
        KeyError: If `dataset_key` does not match any registered dataset YAML.

    Example:
        >>> X_df, y, specs = load("ckd")
    """
    adapters = load_registered_adapters(use_canonical_dir=True, base_dir=base_dir)
    resolved = CANONICAL_ALIAS_MAP.get(dataset_key, dataset_key)
    if resolved not in adapters:
        raise KeyError(f"Unknown dataset key '{dataset_key}'. Registered: {sorted(adapters.keys())}")
    adapter = adapters[resolved]
    X_clean, y = adapter.load_and_prepare()
    X_valid = validate_against_adapter(adapter, X_clean)
    specs = build_feature_specs(adapter)
    return X_valid, y, specs
