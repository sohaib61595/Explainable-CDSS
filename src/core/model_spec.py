"""
Plug-in ModelSpec Abstraction & Bounded Optuna Hyperparameter Search (§2.2 & §2.3).
Provides config-driven estimator instantiation & CPU-fast deterministic tuning strictly inside
training folds without leakage or tuning to chase arbitrary global AUROC cutoffs (§2.1 #3).
"""

from typing import Any, Callable, Dict, Optional, Type
import numpy as np
import optuna
from pydantic import BaseModel, Field
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from catboost import CatBoostClassifier

from src.config import SEED

optuna.logging.set_verbosity(optuna.logging.WARNING)


class ModelSpec(BaseModel):
    family: str
    is_primary_tree: bool = True
    fixed_params: Dict[str, Any] = Field(default_factory=dict)
    search_space: Dict[str, Any] = Field(default_factory=dict)

    def get_estimator_cls(self) -> Type:
        mapping = {
            "LightGBM": LGBMClassifier,
            "XGBoost": XGBClassifier,
            "CatBoost": CatBoostClassifier,
            "RandomForest": RandomForestClassifier,
            "MLPClassifier_CPU_Sanity": MLPClassifier,
        }
        if self.family not in mapping:
            raise ValueError(f"Unsupported model family: {self.family}")
        return mapping[self.family]

    def build_estimator(self, params_override: Optional[Dict[str, Any]] = None, seed: int = SEED) -> Any:
        params = dict(self.fixed_params)
        if params_override:
            params.update(params_override)
        cls = self.get_estimator_cls()
        if "CatBoost" in self.family:
            params["random_seed"] = seed
        else:
            params["random_state"] = seed
        return cls(**params)


def get_default_model_specs() -> Dict[str, ModelSpec]:
    return {
        "LightGBM": ModelSpec(
            family="LightGBM",
            is_primary_tree=True,
            fixed_params={
                "n_estimators": 100, "max_depth": 4, "num_leaves": 15,
                "learning_rate": 0.05, "subsample_for_bin": 500, "n_jobs": 1, "verbose": -1,
            },
            search_space={
                "n_estimators": ("int", 60, 140),
                "max_depth": ("int", 3, 5),
                "learning_rate": ("float", 0.03, 0.12),
            },
        ),
        "XGBoost": ModelSpec(
            family="XGBoost",
            is_primary_tree=True,
            fixed_params={
                "n_estimators": 100, "max_depth": 4, "learning_rate": 0.05,
                "eval_metric": "logloss", "n_jobs": 1, "verbosity": 0,
            },
            search_space={
                "n_estimators": ("int", 60, 140),
                "max_depth": ("int", 3, 5),
                "learning_rate": ("float", 0.03, 0.12),
            },
        ),
        "CatBoost": ModelSpec(
            family="CatBoost",
            is_primary_tree=True,
            fixed_params={
                "iterations": 120, "depth": 4, "learning_rate": 0.05,
                "thread_count": 1, "verbose": 0,
            },
            search_space={
                "iterations": ("int", 80, 160),
                "depth": ("int", 3, 5),
                "learning_rate": ("float", 0.03, 0.12),
            },
        ),
        "RandomForest": ModelSpec(
            family="RandomForest",
            is_primary_tree=False,
            fixed_params={"n_estimators": 100, "max_depth": 5, "n_jobs": 1},
            search_space={"n_estimators": ("int", 80, 150), "max_depth": ("int", 4, 7)},
        ),
        "MLPClassifier_CPU_Sanity": ModelSpec(
            family="MLPClassifier_CPU_Sanity",
            is_primary_tree=False,
            fixed_params={"hidden_layer_sizes": (64, 32), "max_iter": 350, "early_stopping": True},
            search_space={},
        ),
    }


def tune_spec_inner_cv(
    spec: ModelSpec,
    pipeline_factory: Callable[[Any], Any],
    X_train: Any,
    y_train: np.ndarray,
    n_trials: int = 4,
    seed: int = SEED,
) -> Dict[str, Any]:
    """
    Executes Optuna inner 3-fold optimization strictly inside training fold on log-loss/Brier
    (neg_brier_score) to encourage proper probability calibration rather than chasing arbitrary AUROC targets (§2.1 #3).
    """
    if not spec.search_space or n_trials <= 1:
        return dict(spec.fixed_params)

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", sampler=sampler)
    inner_cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=seed)

    def objective(trial: optuna.Trial) -> float:
        cand_params: Dict[str, Any] = {}
        for pname, pspec in spec.search_space.items():
            ptype, low, high = pspec
            if ptype == "int":
                cand_params[pname] = trial.suggest_int(pname, int(low), int(high))
            elif ptype == "float":
                cand_params[pname] = trial.suggest_float(pname, float(low), float(high))
        clf = spec.build_estimator(cand_params, seed=seed)
        pipe = pipeline_factory(clf)
        scores = cross_val_score(pipe, X_train, y_train, cv=inner_cv, scoring="neg_brier_score")
        return float(np.mean(scores))

    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    merged = dict(spec.fixed_params)
    merged.update(study.best_params)
    return merged
