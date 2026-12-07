"""CPU-only baseline estimator builders configured from `configs/models/*.yaml` (`cdss.models.baselines`, L1, §4).

Purpose:
    Builds interpretable linear (`LogisticRegression` L1), shallow CART, glassbox EBM, and CPU MLP baselines.
Why:
    Satisfies L1 benchmarking (`Chadaga 2024`; `Aiosa 2023`) and D-001 shallow baseline principles.
"""

from typing import Any

from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.tree import DecisionTreeClassifier

from cdss.config import get_model_config
from cdss.seeds import get_global_seed


def build_baseline_estimator(model_key: str) -> Any:
    """Instantiate a seeded CPU baseline estimator from `configs/models/<model_key>.yaml`.

    Purpose:
        Provides zero-magic-number construction of linear, tree, EBM, RF, and MLP baselines.
    Why:
        Centralizes hyperparameters in YAML configs per §4 and §5.

    Args:
        model_key: Model YAML stem (`"lr_l1"`, `"cart"`, `"ebm"`, `"rf"`, `"mlp"`).

    Returns:
        Unfitted scikit-learn / interpret estimator instance with explicit seed.

    Raises:
        ValueError: If `model_key` is unsupported as a baseline family.

    Example:
        >>> clf = build_baseline_estimator("lr_l1")
    """
    cfg = dict(get_model_config(model_key))
    cfg.pop("family", None)
    cfg.pop("cpu_only", None)
    seed = int(cfg.pop("random_state", get_global_seed()))

    if model_key == "lr_l1":
        return LogisticRegression(random_state=seed, **cfg)
    if model_key == "cart":
        return DecisionTreeClassifier(random_state=seed, **cfg)
    if model_key == "ebm":
        return ExplainableBoostingClassifier(random_state=seed, **cfg)
    if model_key == "rf":
        return RandomForestClassifier(random_state=seed, **cfg)
    if model_key == "mlp":
        hl = tuple(cfg.pop("hidden_layer_sizes", [64, 32]))
        return MLPClassifier(hidden_layer_sizes=hl, random_state=seed, **cfg)
    raise ValueError(f"Unsupported baseline model_key: {model_key}")
