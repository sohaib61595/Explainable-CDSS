"""CPU-only baseline estimator builders configured from `configs/models/*.yaml` (`cdss.models.baselines`, L1, §4, P5).

Purpose:
    Builds LogisticRegression (L1), shallow CART (depth <= 4), ExplainableBoostingClassifier (EBM),
    DummyClassifier (prior baseline), RandomForest, MLP, and the HF 2-feature parsimony model
    (`ejection_fraction` + `serum_creatinine`).
Why:
    Satisfies L1 benchmarking (`Chadaga 2024`; `Aiosa 2023`) and D-001 shallow baseline principles.
"""

from typing import Any, List, Optional

from interpret.glassbox import ExplainableBoostingClassifier
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from cdss.config import get_model_config
from cdss.seeds import get_global_seed


class HFParsimonyBaseline(BaseEstimator, ClassifierMixin):
    """Heart Failure 2-feature clinical parsimony model (`ejection_fraction` + `serum_creatinine`).

    Source:
        Chicco & Jurman (2020), BMC Medical Informatics and Decision Making (DOI: 10.1186/s12911-020-1023-5).
    """

    TARGET_COLUMNS = ("ejection_fraction", "serum_creatinine")

    def __init__(self, random_state: int = 42, C: float = 1.0) -> None:
        self.random_state = int(random_state)
        self.C = float(C)
        self.classes_ = np.array([0, 1])
        self.feature_indices_: List[int] = [4, 7]
        self.pipe_: Optional[Pipeline] = None

    def _slice_pair(self, X: object) -> np.ndarray:
        if isinstance(X, pd.DataFrame):
            cols = [c for c in self.TARGET_COLUMNS if c in X.columns]
            if len(cols) == 2:
                return X[cols].to_numpy(dtype=float)
        arr = np.asarray(X, dtype=float)
        if arr.shape[1] == 2:
            return arr
        return arr[:, self.feature_indices_]

    def fit(self, X: object, y: np.ndarray) -> "HFParsimonyBaseline":
        if isinstance(X, pd.DataFrame):
            col_list = [str(c) for c in X.columns]
            if all(c in col_list for c in self.TARGET_COLUMNS):
                self.feature_indices_ = [col_list.index(c) for c in self.TARGET_COLUMNS]
        X_pair = self._slice_pair(X)
        y_arr = np.asarray(y, dtype=int)
        self.classes_ = np.unique(y_arr)
        self.pipe_ = Pipeline(
            [
                ("imp", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(C=self.C, max_iter=500, random_state=self.random_state)),
            ]
        )
        self.pipe_.fit(X_pair, y_arr)
        return self

    def predict_proba(self, X: object) -> np.ndarray:
        if self.pipe_ is None:
            raise RuntimeError("HFParsimonyBaseline must be fitted before predict_proba().")
        return self.pipe_.predict_proba(self._slice_pair(X))

    def predict(self, X: object) -> np.ndarray:
        probs = self.predict_proba(X)[:, 1]
        return (probs >= 0.5).astype(int)


def build_baseline_estimator(model_key: str, seed_override: Optional[int] = None) -> Any:
    """Instantiate a seeded CPU baseline estimator from `configs/models/<model_key>.yaml`.

    Args:
        model_key: Model key (`"dummy"`, `"lr_l1"`, `"cart"`, `"ebm"`, `"rf"`, `"mlp"`, `"hf_parsimony"`).
        seed_override: Optional random seed override for multi-seed reproducibility runs.
    """
    if model_key == "hf_parsimony":
        seed = get_global_seed() if seed_override is None else int(seed_override)
        return HFParsimonyBaseline(random_state=seed)

    cfg = dict(get_model_config(model_key))
    cfg.pop("family", None)
    cfg.pop("cpu_only", None)
    cfg_seed = int(cfg.pop("random_state", get_global_seed()))
    seed = cfg_seed if seed_override is None else int(seed_override)

    if model_key == "dummy":
        return DummyClassifier(**cfg)
    if model_key == "lr_l1":
        return LogisticRegression(random_state=seed, **cfg)
    if model_key == "cart":
        if int(cfg.get("max_depth", 3)) > 4:
            cfg["max_depth"] = 4
        return DecisionTreeClassifier(random_state=seed, **cfg)
    if model_key == "ebm":
        return ExplainableBoostingClassifier(random_state=seed, **cfg)
    if model_key == "rf":
        return RandomForestClassifier(random_state=seed, **cfg)
    if model_key == "mlp":
        hl = tuple(cfg.pop("hidden_layer_sizes", [64, 32]))
        return MLPClassifier(hidden_layer_sizes=hl, random_state=seed, **cfg)
    raise ValueError(f"Unsupported baseline model_key: {model_key}")


__all__ = ["HFParsimonyBaseline", "build_baseline_estimator"]
