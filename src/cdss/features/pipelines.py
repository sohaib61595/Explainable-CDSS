"""Leak-free sklearn Pipeline/ColumnTransformer builder (`cdss.features.pipelines`, Operating Rule #3, §4, P4).

Purpose:
    Builds fold-isolated sklearn preprocessing + modeling pipelines directly from adapter configs
    and `FeatureSpec` policies (missingness indicators, Li-2025 filter, IQR winsorization with
    clinically meaningful exclusions, median/mode imputation vs native-NaN GBDT passthrough,
    verified clinical derived biomarkers, compact encoding, optional filter selection & scaling).
Why:
    Guarantees every statistical fit occurs strictly inside CV training folds.
"""

from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from cdss.config import get_dataset_config, get_global_config
from cdss.data.schema import FeatureSpec
from cdss.features.clinical_derived import ClinicalDerivedTransformer
from cdss.features.missingness import FoldMissingnessIndicator, LiLowMissingnessFilter
from cdss.features.outliers import IQRWinsorizer
from cdss.features.selection import FilterFeatureSelector
from src.data.preprocessing import build_adapter_pipeline, get_transformed_feature_names


class DataFrameImputer(BaseEstimator, TransformerMixin):
    """Fold-fitted median (continuous/int) & mode (binary/categorical) imputer returning a DataFrame."""

    def __init__(self, impute_mode: str = "median") -> None:
        if impute_mode not in {"median", "native_nan"}:
            raise ValueError(f"Unsupported impute_mode '{impute_mode}'.")
        self.impute_mode = impute_mode
        self.columns_: List[str] = []
        self.fill_values_: Dict[str, float] = {}

    def fit(self, X: object, y: Optional[np.ndarray] = None) -> "DataFrameImputer":
        df = X.copy() if isinstance(X, pd.DataFrame) else pd.DataFrame(np.asarray(X, dtype=float))
        self.columns_ = [str(c) for c in df.columns]
        self.fill_values_ = {}
        if self.impute_mode == "native_nan":
            return self
        for col in self.columns_:
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(s) == 0:
                self.fill_values_[col] = 0.0
            elif len(s.unique()) <= 4:
                # Binary / low-cardinality categorical -> training mode
                self.fill_values_[col] = float(s.mode().iloc[0])
            else:
                self.fill_values_[col] = float(s.median())
        return self

    def transform(self, X: object) -> pd.DataFrame:
        df = (
            X.copy()
            if isinstance(X, pd.DataFrame)
            else pd.DataFrame(np.asarray(X, dtype=float), columns=self.columns_)
        )
        if self.impute_mode == "native_nan":
            return df[self.columns_].astype(float)
        out = df[self.columns_].copy()
        for col in self.columns_:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(self.fill_values_[col])
        return out.astype(float)

    def get_feature_names_out(self, input_features: Optional[Sequence[str]] = None) -> np.ndarray:
        return np.asarray(self.columns_, dtype=object)


class DataFrameScaler(BaseEstimator, TransformerMixin):
    """StandardScaler preserving DataFrame column names for interpretable linear/MLP baselines."""

    def __init__(self) -> None:
        self.scaler_ = StandardScaler()
        self.columns_: List[str] = []

    def fit(self, X: object, y: Optional[np.ndarray] = None) -> "DataFrameScaler":
        df = X if isinstance(X, pd.DataFrame) else pd.DataFrame(np.asarray(X, dtype=float))
        self.columns_ = [str(c) for c in df.columns]
        self.scaler_.fit(df.to_numpy(dtype=float))
        return self

    def transform(self, X: object) -> pd.DataFrame:
        df = (
            X
            if isinstance(X, pd.DataFrame)
            else pd.DataFrame(np.asarray(X, dtype=float), columns=self.columns_)
        )
        arr = self.scaler_.transform(df.to_numpy(dtype=float))
        return pd.DataFrame(arr, columns=self.columns_, index=df.index)

    def get_feature_names_out(self, input_features: Optional[Sequence[str]] = None) -> np.ndarray:
        return np.asarray(self.columns_, dtype=object)


def build_feature_pipeline(
    dataset_key: str,
    estimator: Optional[Any] = None,
    feature_specs: Optional[Sequence[FeatureSpec]] = None,
    *,
    add_indicators: Optional[bool] = None,
    indicator_threshold: Optional[float] = None,
    low_missing_filter: Optional[bool] = None,
    max_missing_fraction: Optional[float] = None,
    winsorize: bool = True,
    winsor_k: Optional[float] = None,
    impute_mode: str = "median",
    add_clinical_derived: Optional[bool] = None,
    selection_method: Optional[str] = None,
    selection_top_k: Optional[int] = None,
    scale_numeric: bool = False,
) -> Pipeline:
    """Build a complete leak-free sklearn Pipeline parameterized by dataset YAML + FeatureSpecs (§6 P4).

    Args:
        dataset_key: Registered dataset YAML stem (`heart_failure`, `diabetes_early`, `ckd`, `ed_triage`).
        estimator: Optional downstream classifier step named `"classifier"`.
        feature_specs: Optional list of `FeatureSpec` contracts overriding winsor exclusions cleanly.
        add_indicators: Whether to fit `FoldMissingnessIndicator`. Defaults to adapter YAML.
        indicator_threshold: Missingness cutoff (`global.yaml` default `0.05`).
        low_missing_filter: Whether to fit Li-2025 missingness filter. Defaults to adapter YAML.
        max_missing_fraction: Threshold for dropping sparse columns (`0.25`).
        winsorize: Enable train-fold `IQRWinsorizer` (excluding disabled columns).
        winsor_k: Tukey IQR multiplier (`1.5`).
        impute_mode: `"median"` (median/mode train imputation) or `"native_nan"` (GBDT ablation).
        add_clinical_derived: Enable verified stateless clinical formulas (guarded by inputs).
        selection_method: Optional `"mutual_info"` or `"pearson"` filter inside CV.
        selection_top_k: Optional top-k feature budget when filter selection is enabled.
        scale_numeric: Apply fold-fitted `DataFrameScaler` (required for `lr_l1` and `mlp`).
    """
    g_cfg = get_global_config()
    ds_cfg = get_dataset_config(dataset_key)
    pre_cfg = ds_cfg.get("preprocessing", {})
    feat_cfg = g_cfg.get("features", {})

    resolved_ind = (
        bool(pre_cfg.get("add_missing_indicator", False)) if add_indicators is None else add_indicators
    )
    resolved_ind_thr = (
        float(feat_cfg.get("missingness_indicator_threshold", 0.05))
        if indicator_threshold is None
        else indicator_threshold
    )
    resolved_flt = (
        bool(pre_cfg.get("filter_high_missing", False)) if low_missing_filter is None else low_missing_filter
    )
    resolved_flt_thr = (
        float(pre_cfg.get("max_missing_fraction", 0.25))
        if max_missing_fraction is None
        else max_missing_fraction
    )
    resolved_k = (
        float(pre_cfg.get("winsorize_iqr_k", feat_cfg.get("winsor_iqr_k", 1.5)))
        if winsor_k is None
        else winsor_k
    )
    resolved_derived = (
        bool(pre_cfg.get("clinical_derived_enabled", False))
        if add_clinical_derived is None
        else add_clinical_derived
    )

    disabled_winsor = list(pre_cfg.get("winsor_disabled_columns", []))
    if feature_specs is not None:
        spec_disabled = [s.name for s in feature_specs if (not s.winsorize) and (s.deny_reason is None)]
        for col in spec_disabled:
            if col not in disabled_winsor:
                disabled_winsor.append(col)

    steps: List[Any] = []
    if resolved_ind:
        steps.append(("missing_indicator", FoldMissingnessIndicator(threshold=resolved_ind_thr)))
    if resolved_flt:
        steps.append(("low_missing_filter", LiLowMissingnessFilter(max_missing_fraction=resolved_flt_thr)))
    if winsorize:
        steps.append(("winsorizer", IQRWinsorizer(k=resolved_k, disabled_columns=disabled_winsor)))
    steps.append(("imputer", DataFrameImputer(impute_mode=impute_mode)))
    if resolved_derived:
        steps.append(("clinical_derived", ClinicalDerivedTransformer(enabled=True)))
    if selection_method is not None:
        steps.append(
            ("feature_selector", FilterFeatureSelector(method=selection_method, top_k=selection_top_k))
        )
    if scale_numeric:
        steps.append(("scaler", DataFrameScaler()))
    if estimator is not None:
        steps.append(("classifier", estimator))
    return Pipeline(steps)


__all__ = [
    "DataFrameImputer",
    "DataFrameScaler",
    "build_adapter_pipeline",
    "build_feature_pipeline",
    "get_transformed_feature_names",
]
