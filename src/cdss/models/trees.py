"""Primary CPU gradient-boosted tree builders configured via YAML (`cdss.models.trees`, L1, §4).

Purpose:
    Instantiates `LightGBM`, `XGBoost`, and `CatBoost` estimators from `configs/models/*.yaml`.
Why:
    Implements L1 primary tabular tree ensembles with explicit single-core determinism.
"""

from typing import Any

from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

from cdss.config import get_model_config
from cdss.seeds import get_global_seed
from src.core.model_spec import ModelSpec, get_default_model_specs


def build_tree_estimator(model_key: str) -> Any:
    """Instantiate a seeded CPU gradient-boosted tree classifier from YAML config.

    Purpose:
        Loads hyperparameters strictly from `configs/models/{lgbm,xgb,catboost}.yaml`.
    Why:
        Satisfies Operating Rule #8 (explicit seed), §1 L1, and §5 YAML-driven configs.

    Args:
        model_key: Model key (`"lgbm"`, `"xgb"`, or `"catboost"`).

    Returns:
        Unfitted seeded GBDT classifier instance.

    Raises:
        ValueError: If `model_key` is not a supported primary tree ensemble.

    Example:
        >>> clf = build_tree_estimator("lgbm")
    """
    cfg = dict(get_model_config(model_key))
    cfg.pop("family", None)
    cfg.pop("cpu_only", None)
    seed = int(cfg.pop("random_state", cfg.pop("random_seed", get_global_seed())))

    if model_key == "lgbm":
        return LGBMClassifier(random_state=seed, **cfg)
    if model_key == "xgb":
        return XGBClassifier(random_state=seed, **cfg)
    if model_key == "catboost":
        return CatBoostClassifier(random_seed=seed, **cfg)
    raise ValueError(f"Unsupported tree model_key: {model_key}")


__all__ = ["ModelSpec", "get_default_model_specs", "build_tree_estimator"]
