"""Canonical FeatureSpec & Pandera schema validation under `cdss.data.schema` (§3.6, §6 P2).

Purpose:
    Defines Pydantic `FeatureSpec` carrying UI labels, units, bounds, clinical directions,
    and deny-list metadata alongside Pandera dataframe validation helpers.
Why:
    Unifies schema documentation, intake form generation, and leak prevention (`D-005`, `P2`).
"""

from typing import Any, List, Optional

import pandas as pd
from pydantic import BaseModel

from cdss.config import get_canonical_schema
from src.core.adapter import ConfigDrivenDiseaseAdapter


class FeatureSpec(BaseModel):
    """Unified predictor contract (`§6 P2`, extended with P4 winsorization policy)."""

    name: str
    label_en: str
    label_ur: str
    dtype: str
    unit: str
    valid_min: Optional[float] = None
    valid_max: Optional[float] = None
    allowed_values: Optional[List[Any]] = None
    clinical_direction: str = "unspecified"
    group: str = "clinical"
    required_for_inference: bool = False
    winsorize: bool = True
    feature_role: str = "numeric"
    deny_reason: Optional[str] = None


def build_feature_specs(adapter: ConfigDrivenDiseaseAdapter) -> List[FeatureSpec]:
    """Build typed `FeatureSpec` list for a registered adapter including leakage deny entries.

    Purpose:
        Converts YAML metadata + clinical expectations + leakage deny-list into unified specs.
    Why:
        Enables P2 acceptance (`cdss.data.registry.load("ckd")` returns validated df + FeatureSpecs).

    Args:
        adapter: Instantiated `ConfigDrivenDiseaseAdapter`.

    Returns:
        List of validated `FeatureSpec` items covering active inputs and denied fields.

    Raises:
        None.

    Example:
        >>> # specs = build_feature_specs(adapter)
        >>> pass
    """
    exp_map = {e.feature: e.expected_direction for e in adapter.clinical_expectations}
    meta_by_col = {f.canonical_field: f for f in adapter.input_form_metadata}
    disabled_winsor = {
        str(c).lower() for c in adapter.cfg.get("preprocessing", {}).get("winsor_disabled_columns", [])
    }
    specs: List[FeatureSpec] = []

    X_df, _ = adapter.load_and_prepare()
    for col in X_df.columns:
        ui = meta_by_col.get(col)
        uniq_vals = set(pd.to_numeric(X_df[col], errors="coerce").dropna().unique().tolist())
        is_binary = len(uniq_vals) <= 2 and uniq_vals.issubset({0.0, 1.0})
        role = (
            "binary"
            if (ui and ui.field_type == "binary") or is_binary
            else ("categorical" if (ui and ui.field_type == "category") else "numeric")
        )
        specs.append(
            FeatureSpec(
                name=col,
                label_en=ui.label_en if ui else col.replace("_", " ").title(),
                label_ur=ui.label_ur if ui else "",
                dtype=ui.field_type if ui else str(X_df[col].dtype),
                unit=ui.unit if ui else "unitless",
                valid_min=float(ui.valid_range[0]) if ui else None,
                valid_max=float(ui.valid_range[1]) if ui else None,
                allowed_values=ui.category_options if ui else None,
                clinical_direction=exp_map.get(col, "unspecified"),
                group=ui.group if ui else "labs",
                required_for_inference=bool(ui is not None),
                winsorize=(role == "numeric") and (col.lower() not in disabled_winsor),
                feature_role=role,
                deny_reason=None,
            )
        )

    for denied in adapter.leakage_deny_list:
        if denied not in {s.name for s in specs}:
            specs.append(
                FeatureSpec(
                    name=denied,
                    label_en=denied,
                    label_ur="",
                    dtype="denied",
                    unit="N/A",
                    clinical_direction="forbidden_leakage",
                    group="leakage_denylist",
                    required_for_inference=False,
                    deny_reason="Excluded via adapter leakage_deny_list (target, ID, or post-baseline variable).",
                )
            )
    return specs


def validate_against_adapter(adapter: ConfigDrivenDiseaseAdapter, df_features: pd.DataFrame) -> pd.DataFrame:
    """Validate cleaned predictor dataframe using the adapter's Pandera schema and leakage deny-list.

    Purpose:
        Prevents schema drift or forbidden target/follow-up columns entering CV folds.
    Why:
        Implements Operating Rule #3 (leakage guard) and §2.3 Pandera validation.

    Args:
        adapter: Instantiated `ConfigDrivenDiseaseAdapter`.
        df_features: Cleaned feature dataframe prior to splitting.

    Returns:
        Schema-validated feature dataframe.

    Raises:
        ValueError: If leakage deny-list columns remain in `df_features`.

    Example:
        >>> # df_ok = validate_against_adapter(adapter, X_clean)
        >>> pass
    """
    adapter.assert_no_leakage_columns(list(df_features.columns))
    return adapter.validate_schema(df_features)


def get_overlapping_concepts() -> List[str]:
    """List harmonized concept keys from `configs/canonical_schema.yaml` (§3.6)."""
    schema = get_canonical_schema()
    return sorted(schema.get("concepts", {}).keys())


def detect_unit_suspicion(patient_record: dict) -> List[str]:
    """Detect probable clinical unit mismatches (`mg/dL` vs `umol/L`, `C` vs `F`, `k/uL` vs `/uL`)."""
    warnings: List[str] = []
    for ckey in ("creatinine", "sc", "serum_creatinine"):
        val = patient_record.get(ckey)
        if val not in (None, ""):
            try:
                f = float(val)
                if 15.0 < f <= 35.0:
                    warnings.append(
                        f"Unit suspicion ({ckey}={f}): unusually elevated mg/dL (>15); verify not entered in umol/L."
                    )
                elif f > 35.0:
                    warnings.append(
                        f"Unit mismatch ({ckey}={f}): exceeds mg/dL plausibility (>35); probable umol/L input."
                    )
            except (TypeError, ValueError):
                pass
    tval = (
        patient_record.get("temperature")
        if patient_record.get("temperature") not in (None, "")
        else patient_record.get("temp")
    )
    if tval not in (None, ""):
        try:
            tf = float(tval)
            if 30.0 <= tf <= 45.0:
                warnings.append(
                    f"Unit suspicion (temperature={tf}): appears in Celsius (°C) where Fahrenheit [90-109°F] is expected."
                )
            elif tf > 115.0:
                warnings.append(
                    f"Unit mismatch (temperature={tf}): exceeds physiologic Fahrenheit limits (>115°F)."
                )
        except (TypeError, ValueError):
            pass
    pval = patient_record.get("platelets")
    if pval not in (None, ""):
        try:
            pf = float(pval)
            if 0.0 < pf < 1000.0:
                warnings.append(
                    f"Unit note (platelets={pf}): value <1,000 interpreted as k/uL (auto-scaled x1,000 to /uL in HF)."
                )
        except (TypeError, ValueError):
            pass
    return warnings
