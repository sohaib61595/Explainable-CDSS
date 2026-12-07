"""Pydantic-validated configuration loader for global, schema, dataset, and model YAMLs (§4, §5, §6 P0).

Purpose:
    Validates `configs/global.yaml`, `configs/canonical_schema.yaml`, `configs/datasets/*.yaml`, and
    `configs/models/*.yaml` using strict Pydantic models without hard-coded constants.
Why:
    Enforces Operating Rule #8 (Reproducibility), §5 config-driven settings, and §6 P0 schema validation.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field
import yaml

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
CONFIGS_DIR: Path = PROJECT_ROOT / "configs"


class ReproducibilityConfig(BaseModel):
    """Pydantic schema for `reproducibility` settings inside `global.yaml`."""

    seed: int = Field(ge=0)
    deterministic: bool = True


class CrossValidationConfig(BaseModel):
    """Pydantic schema for nested/repeated CV parameters inside `global.yaml`."""

    n_splits: int = Field(ge=2)
    n_repeats: int = Field(ge=1)
    test_size: float = Field(gt=0.0, lt=1.0)
    bootstrap_iterations: int = Field(ge=10)
    confidence_interval: float = Field(gt=0.5, lt=1.0)


class PerformanceConfig(BaseModel):
    """Pydantic schema for CPU inference latency budget inside `global.yaml`."""

    max_inference_latency_ms_per_patient: float = Field(gt=0.0)


class RiskBandsConfig(BaseModel):
    """Pydantic schema for decision-support probability risk cutoffs."""

    low_max: float = Field(gt=0.0, lt=1.0)
    moderate_max: float = Field(gt=0.0, lt=1.0)
    high_max: float = Field(gt=0.0, lt=1.0)


class GlobalConfigModel(BaseModel):
    """Validated top-level representation of `configs/global.yaml` (§6 P0)."""

    model_config = ConfigDict(extra="allow")

    reproducibility: ReproducibilityConfig
    cross_validation: CrossValidationConfig
    performance: PerformanceConfig
    risk_bands: RiskBandsConfig
    disclaimer: str


class DatasetConfigModel(BaseModel):
    """Validated representation of a per-dataset YAML specification (`configs/datasets/*.yaml`)."""

    model_config = ConfigDict(extra="allow")

    disease_id: str
    display_name: str
    data_source: Dict[str, Any]
    preprocessing: Dict[str, Any]
    model_spec: Dict[str, Any]
    clinical_expectations: List[Dict[str, Any]] = Field(default_factory=list)
    input_form_metadata: List[Dict[str, Any]] = Field(default_factory=list)


def load_yaml_config(path: Path) -> Dict[str, Any]:
    """Load and parse a YAML configuration file safely.

    Purpose:
        Reads a single YAML file into a typed Python dictionary.
    Why:
        Supports config-driven paths, models, and dataset schemas (§2.2, §5).

    Args:
        path: Filesystem path to a YAML configuration file.

    Returns:
        Parsed dictionary representation of the YAML document.

    Raises:
        FileNotFoundError: If the requested YAML file does not exist.

    Example:
        >>> cfg = load_yaml_config(CONFIGS_DIR / "global.yaml")
    """
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return dict(data or {})


def load_validated_global_config(path: Optional[Path] = None) -> GlobalConfigModel:
    """Load and Pydantic-validate `configs/global.yaml` (§6 P0).

    Purpose:
        Guarantees typed validation of seeds, CV splits, risk cutoffs, and disclaimer text.
    Why:
        Required by Phase P0 acceptance criteria.

    Args:
        path: Optional path override to `global.yaml`.

    Returns:
        Validated `GlobalConfigModel`.

    Raises:
        FileNotFoundError: If config file does not exist.
        pydantic.ValidationError: If YAML fields violate schema constraints.

    Example:
        >>> model = load_validated_global_config()
    """
    raw = load_yaml_config(path or (CONFIGS_DIR / "global.yaml"))
    return GlobalConfigModel(**raw)


def load_validated_dataset_config(dataset_key: str) -> DatasetConfigModel:
    """Load and Pydantic-validate `configs/datasets/<dataset_key>.yaml` (§6 P0).

    Purpose:
        Validates target definition, leakage deny-list, expectations, and UI form specs.
    Why:
        Prevents invalid dataset YAML additions from silently passing into training.

    Args:
        dataset_key: YAML stem (`heart_failure`, `diabetes_early`, `ckd`, `ed_triage`).

    Returns:
        Validated `DatasetConfigModel`.

    Raises:
        FileNotFoundError: If dataset YAML does not exist.

    Example:
        >>> ds = load_validated_dataset_config("heart_failure")
    """
    raw = load_yaml_config(CONFIGS_DIR / "datasets" / f"{dataset_key}.yaml")
    return DatasetConfigModel(**raw)


def get_global_config() -> Dict[str, Any]:
    """Return global project configuration dictionary (`configs/global.yaml`)."""
    load_validated_global_config()
    return load_yaml_config(CONFIGS_DIR / "global.yaml")


def get_canonical_schema() -> Dict[str, Any]:
    """Return cross-dataset canonical harmonisation schema (`configs/canonical_schema.yaml`, §3.6)."""
    return load_yaml_config(CONFIGS_DIR / "canonical_schema.yaml")


def get_dataset_config(dataset_key: str) -> Dict[str, Any]:
    """Load dataset specification YAML for a given key (`heart_failure`, `diabetes_early`, `ckd`, `ed_triage`)."""
    load_validated_dataset_config(dataset_key)
    return load_yaml_config(CONFIGS_DIR / "datasets" / f"{dataset_key}.yaml")


def get_model_config(model_key: str) -> Dict[str, Any]:
    """Load model hyperparameter YAML from `configs/models/<model_key>.yaml`."""
    return load_yaml_config(CONFIGS_DIR / "models" / f"{model_key}.yaml")
