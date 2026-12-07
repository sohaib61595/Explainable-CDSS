"""Leak-free sklearn Pipeline builder wrappers (`cdss.features.pipelines`, Operating Rule #3, §4).

Purpose:
    Re-exports `build_adapter_pipeline` and `get_transformed_feature_names`.
Why:
    Guarantees every imputer, indicator, missingness filter, and scaler fits inside CV training folds.
"""

from src.data.preprocessing import build_adapter_pipeline, get_transformed_feature_names

__all__ = ["build_adapter_pipeline", "get_transformed_feature_names"]
