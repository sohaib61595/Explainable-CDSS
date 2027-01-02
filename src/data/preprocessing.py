"""
Leak-Free Clinical Data Preprocessing Module (L3 & L4)
Rule: Splits happen BEFORE any fitted transformation.
All filters, imputers, missingness indicators, scalers, and encoders are fitted
strictly inside sklearn Pipeline on training folds only.
No SMOTE or synthetic oversampling by default (Gencer 2026).
"""

import os
import re
from typing import Optional
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from src.data.missingness import MissingnessThresholdFilter


def clean_str(val):
    if pd.isna(val):
        return np.nan
    s = str(val).strip().lower()
    if s in {"", "?", "nan", "none", "null"}:
        return np.nan
    return re.sub(r"[\t\r\n]", "", s)


class CKDFeatureCleaner(BaseEstimator, TransformerMixin):
    """
    Sanitizes string artifacts ('\\tyes', 'notpresent', '?') and maps to numeric 0/1.
    Stateless transformer so zero leakage can occur across splits.
    """

    BINARY_MAP = {
        "yes": 1.0,
        "no": 0.0,
        "normal": 1.0,
        "abnormal": 0.0,
        "present": 1.0,
        "notpresent": 0.0,
        "good": 1.0,
        "poor": 0.0,
    }

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        df = pd.DataFrame(X).copy()
        for col in df.columns:
            if df[col].dtype == object:
                cleaned = df[col].apply(clean_str)
                mapped = cleaned.map(self.BINARY_MAP)
                if mapped.notnull().sum() > 0.3 * max(len(df), 1):
                    df[col] = mapped
                else:
                    df[col] = pd.to_numeric(cleaned, errors="coerce")
            else:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df.values.astype(float)


class DiabetesFeatureEncoder(BaseEstimator, TransformerMixin):
    """
    Encodes Yes/No symptoms and Gender to binary indicators. Stateless.
    """

    BINARY_MAP = {"yes": 1.0, "no": 0.0, "male": 1.0, "female": 0.0}

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        df = pd.DataFrame(X).copy()
        for col in df.columns:
            if str(col).lower() != "age":
                df[col] = df[col].apply(clean_str).map(self.BINARY_MAP)
            else:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df.values.astype(float)


class TriageFeatureExtractor(BaseEstimator, TransformerMixin):
    """
    Extracts structured vitals, parses pain score, and derives chief complaint flags.
    Stateless transformer: zero data leakage across folds.
    """

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        df = pd.DataFrame(X).copy()
        out_df = pd.DataFrame(index=df.index)
        out_df["temperature"] = pd.to_numeric(df.iloc[:, 2], errors="coerce")
        out_df["heartrate"] = pd.to_numeric(df.iloc[:, 3], errors="coerce")
        out_df["resprate"] = pd.to_numeric(df.iloc[:, 4], errors="coerce")
        out_df["o2sat"] = pd.to_numeric(df.iloc[:, 5], errors="coerce")
        out_df["sbp"] = pd.to_numeric(df.iloc[:, 6], errors="coerce")
        out_df["dbp"] = pd.to_numeric(df.iloc[:, 7], errors="coerce")

        def parse_pain(val):
            if pd.isna(val):
                return np.nan
            s = str(val).strip().lower()
            try:
                v = float(s)
                return float(np.clip(v, 0.0, 10.0))
            except Exception:
                if "severe" in s or "crit" in s:
                    return 9.0
                if "mod" in s:
                    return 5.0
                if "mild" in s:
                    return 2.0
                return np.nan

        out_df["pain_score"] = df.iloc[:, 8].apply(parse_pain)

        cc = df.iloc[:, 10].fillna("").astype(str).str.lower()
        out_df["cc_chest_pain"] = cc.apply(lambda s: 1.0 if ("chest" in s or "cp" in s or "angina" in s) else 0.0)
        out_df["cc_dyspnea"] = cc.apply(lambda s: 1.0 if ("sob" in s or "dyspnea" in s or "breath" in s) else 0.0)
        out_df["cc_abd_pain"] = cc.apply(lambda s: 1.0 if ("abd" in s or "stomach" in s) else 0.0)
        out_df["cc_altered_mental"] = cc.apply(lambda s: 1.0 if ("mental" in s or "confus" in s or "stroke" in s) else 0.0)
        out_df["cc_trauma"] = cc.apply(lambda s: 1.0 if ("fall" in s or "trauma" in s or "mvc" in s) else 0.0)

        return out_df.values.astype(float)


def get_transformed_feature_names(pipeline: Pipeline, base_feature_names: list) -> list:
    """
    Returns exact output feature names after MissingnessThresholdFilter + add_indicator SimpleImputer.
    """
    cols = list(base_feature_names)
    if "missing_filter" in pipeline.named_steps:
        mask = pipeline.named_steps["missing_filter"].get_support()
        cols = [c for c, m in zip(cols, mask) if m]

    if "imputer" in pipeline.named_steps:
        imp = pipeline.named_steps["imputer"]
        if getattr(imp, "indicator_", None) is not None:
            ind_idx = imp.indicator_.features_
            cols = cols + [f"{cols[i]}_missing_ind" for i in ind_idx]
    return cols


def _build_steps(cleaner_step, classifier, filter_high_missing=False, max_missing_fraction=0.25, add_indicator=True, include_scaler=True):
    steps = []
    if cleaner_step is not None:
        steps.append(cleaner_step)
    if filter_high_missing:
        steps.append(("missing_filter", MissingnessThresholdFilter(max_missing_fraction=max_missing_fraction)))
    steps.append(("imputer", SimpleImputer(strategy="median", add_indicator=add_indicator)))
    if include_scaler:
        steps.append(("scaler", StandardScaler()))
    steps.append(("classifier", classifier))
    return Pipeline(steps)


def get_ckd_data_and_pipeline(
    filepath,
    classifier,
    filter_high_missing: bool = False,
    max_missing_fraction: float = 0.25,
    add_indicator: bool = False,
):
    df = pd.read_csv(filepath)
    df.columns = [c.strip() for c in df.columns]

    target_series = df["target"].apply(clean_str).map({"ckd": 1, "notckd": 0})
    valid_idx = target_series.notnull()
    df = df.loc[valid_idx].copy()
    y = target_series.loc[valid_idx].astype(int).values

    feature_cols = [c for c in df.columns if c != "target"]
    X = df[feature_cols].copy()

    pipeline = _build_steps(
        ("cleaner", CKDFeatureCleaner()),
        classifier,
        filter_high_missing=filter_high_missing,
        max_missing_fraction=max_missing_fraction,
        add_indicator=add_indicator,
        include_scaler=True,
    )
    return X, y, feature_cols, pipeline


def get_diabetes_data_and_pipeline(
    filepath,
    classifier,
    filter_high_missing: bool = False,
    max_missing_fraction: float = 0.25,
    add_indicator: bool = False,
):
    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower() for c in df.columns]

    y = df["target"].apply(clean_str).map({"positive": 1, "negative": 0}).astype(int).values
    feature_cols = [c for c in df.columns if c != "target"]
    X = df[feature_cols].copy()

    pipeline = _build_steps(
        ("encoder", DiabetesFeatureEncoder()),
        classifier,
        filter_high_missing=filter_high_missing,
        max_missing_fraction=max_missing_fraction,
        add_indicator=add_indicator,
        include_scaler=True,
    )
    return X, y, feature_cols, pipeline


def get_heart_failure_data_and_pipeline(
    filepath,
    classifier,
    filter_high_missing: bool = False,
    max_missing_fraction: float = 0.25,
    add_indicator: bool = False,
):
    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower() for c in df.columns]

    # Note: 'time' follow-up duration is intentionally excluded to prevent temporal leakage
    y = df["target"].astype(int).values
    feature_cols = [
        "age", "anaemia", "creatinine_phosphokinase", "diabetes",
        "ejection_fraction", "high_blood_pressure", "platelets",
        "serum_creatinine", "serum_sodium", "sex", "smoking"
    ]
    X = df[feature_cols].copy()

    pipeline = _build_steps(
        None,
        classifier,
        filter_high_missing=filter_high_missing,
        max_missing_fraction=max_missing_fraction,
        add_indicator=add_indicator,
        include_scaler=True,
    )
    return X, y, feature_cols, pipeline


YALE_TRIAGE_RAW_COLUMNS = [
    "dep_name",
    "esi",
    "disposition",
    "age",
    "gender",
    "triage_vital_temp",
    "triage_vital_hr",
    "triage_vital_rr",
    "triage_vital_o2",
    "triage_vital_sbp",
    "triage_vital_dbp",
    "cc_chestpain",
    "cc_chesttightness",
    "cc_shortnessofbreath",
    "cc_breathingdifficulty",
    "cc_breathingproblem",
    "cc_abdominalpain",
    "cc_alteredmentalstatus",
    "cc_confusion",
    "cc_strokealert",
    "cc_trauma",
    "cc_fall",
    "cc_motorvehiclecrash",
]

YALE_TRIAGE_VITAL_COLUMNS = [
    "triage_vital_temp",
    "triage_vital_hr",
    "triage_vital_rr",
    "triage_vital_o2",
    "triage_vital_sbp",
    "triage_vital_dbp",
]

YALE_TRIAGE_BASE_FEATURES = [
    "age",
    "sex",
    "temperature",
    "heartrate",
    "resprate",
    "o2sat",
    "sbp",
    "dbp",
    "cc_chest_pain",
    "cc_dyspnea",
    "cc_abd_pain",
    "cc_altered_mental",
    "cc_trauma",
]


def _extract_yale_triage_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Stateless mapper from Yale ED Hong (2018) columns or canonical dict keys to 13 bedside features."""
    out = pd.DataFrame(index=df.index)
    out["age"] = pd.to_numeric(df["age"], errors="coerce") if "age" in df.columns else np.nan
    if "sex" in df.columns:
        out["sex"] = pd.to_numeric(df["sex"], errors="coerce")
    elif "gender" in df.columns:
        out["sex"] = df["gender"].astype(str).str.strip().str.lower().map({"male": 1.0, "female": 0.0, "m": 1.0, "f": 0.0})
    else:
        out["sex"] = np.nan

    vital_map = [
        ("temperature", "triage_vital_temp"),
        ("heartrate", "triage_vital_hr"),
        ("resprate", "triage_vital_rr"),
        ("o2sat", "triage_vital_o2"),
        ("sbp", "triage_vital_sbp"),
        ("dbp", "triage_vital_dbp"),
    ]
    for canon, raw_col in vital_map:
        src = df[canon] if canon in df.columns else (df[raw_col] if raw_col in df.columns else np.nan)
        out[canon] = pd.to_numeric(src, errors="coerce")

    def _any_pos(canon: str, raw_cols: list) -> pd.Series:
        if canon in df.columns:
            return (pd.to_numeric(df[canon], errors="coerce").fillna(0.0) > 0).astype(float)
        acc = pd.Series(0.0, index=df.index)
        for rc in raw_cols:
            if rc in df.columns:
                acc = acc + (pd.to_numeric(df[rc], errors="coerce").fillna(0.0) > 0).astype(float)
        return (acc > 0).astype(float)

    out["cc_chest_pain"] = _any_pos("cc_chest_pain", ["cc_chestpain", "cc_chesttightness"])
    out["cc_dyspnea"] = _any_pos("cc_dyspnea", ["cc_shortnessofbreath", "cc_breathingdifficulty", "cc_breathingproblem"])
    out["cc_abd_pain"] = _any_pos("cc_abd_pain", ["cc_abdominalpain"])
    out["cc_altered_mental"] = _any_pos("cc_altered_mental", ["cc_alteredmentalstatus", "cc_confusion", "cc_strokealert"])
    out["cc_trauma"] = _any_pos("cc_trauma", ["cc_trauma", "cc_fall", "cc_motorvehiclecrash"])
    return out[YALE_TRIAGE_BASE_FEATURES]


class YaleTriageFeatureExtractor(BaseEstimator, TransformerMixin):
    """Stateless transformer for Hong et al. (2018) Yale ED Triage parquet (zero leakage)."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        df = pd.DataFrame(X)
        return _extract_yale_triage_frame(df).values.astype(float)


def load_yale_triage_raw_subset(filepath: str, complete_vitals_only: bool = True):
    """Load only bedside triage-time & site/outcome audit columns from Yale Hong (2018) parquet."""
    import pyarrow.parquet as pq

    available = {f.name for f in pq.ParquetFile(filepath).schema_arrow}
    cols = [c for c in YALE_TRIAGE_RAW_COLUMNS if c in available]
    df = pd.read_parquet(filepath, columns=cols)
    esi_num = pd.to_numeric(df["esi"].astype(str), errors="coerce")
    mask = esi_num.notna()
    if complete_vitals_only:
        vcols_present = [c for c in YALE_TRIAGE_VITAL_COLUMNS if c in df.columns]
        if vcols_present:
            mask = mask & df[vcols_present].notna().all(axis=1)
    df_valid = df.loc[mask].copy().reset_index(drop=True)
    y = (esi_num.loc[mask].values <= 2.0).astype(int)
    return df_valid, y


def get_triage_data_and_pipeline(
    filepath,
    classifier,
    filter_high_missing: bool = False,
    max_missing_fraction: float = 0.25,
    add_indicator: bool = False,
):
    if str(filepath).lower().endswith(".parquet"):
        df_valid, y = load_yale_triage_raw_subset(filepath, complete_vitals_only=True)
        feature_cols = list(YALE_TRIAGE_BASE_FEATURES)
        # Drop target/site/disposition before passing X into pipeline (strict zero-leakage guard)
        X = _extract_yale_triage_frame(df_valid)
        pipeline = _build_steps(
            ("extractor", YaleTriageFeatureExtractor()),
            classifier,
            filter_high_missing=filter_high_missing,
            max_missing_fraction=max_missing_fraction,
            add_indicator=add_indicator,
            include_scaler=True,
        )
        return X, y, feature_cols, pipeline

    df = pd.read_csv(filepath, header=None)
    acuity = pd.to_numeric(df.iloc[:, 9], errors="coerce")
    valid_idx = acuity.notnull()
    df = df.loc[valid_idx].copy()
    y = (acuity.loc[valid_idx] <= 2.0).astype(int).values

    feature_cols = [
        "temperature", "heartrate", "resprate", "o2sat", "sbp", "dbp",
        "pain_score", "cc_chest_pain", "cc_dyspnea", "cc_abd_pain",
        "cc_altered_mental", "cc_trauma"
    ]

    pipeline = _build_steps(
        ("extractor", TriageFeatureExtractor()),
        classifier,
        filter_high_missing=filter_high_missing,
        max_missing_fraction=max_missing_fraction,
        add_indicator=add_indicator,
        include_scaler=True,
    )
    return df, y, feature_cols, pipeline


def load_stateless_numeric_for_audit(dataset_id: str, data_dir: Optional[str] = None):
    """
    Applies ONLY stateless cleaning (no imputation/scaling) so missingness & correlation audits
    can run without leaking values across folds.
    """
    if data_dir is None:
        data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "datasets"))
    from sklearn.dummy import DummyClassifier
    dummy = DummyClassifier(strategy="most_frequent")

    if dataset_id == "chronic_kidney_disease":
        X, y, feats, _ = get_ckd_data_and_pipeline(os.path.join(data_dir, "chronic_kidney_disease.csv"), dummy)
        arr = CKDFeatureCleaner().transform(X)
        return pd.DataFrame(arr, columns=feats), y, feats
    elif dataset_id == "early_stage_diabetes":
        X, y, feats, _ = get_diabetes_data_and_pipeline(os.path.join(data_dir, "early_stage_diabetes.csv"), dummy)
        arr = DiabetesFeatureEncoder().transform(X)
        return pd.DataFrame(arr, columns=feats), y, feats
    elif dataset_id == "pakistan_heart_failure":
        X, y, feats, _ = get_heart_failure_data_and_pipeline(os.path.join(data_dir, "pakistan_heart_failure.csv"), dummy)
        return X.copy(), y, feats
    elif dataset_id == "triage_acuity":
        yale_path = os.path.join(data_dir, "Yale_ED_Triage_Hong2018.parquet")
        if os.path.exists(yale_path):
            X, y, feats, _ = get_triage_data_and_pipeline(yale_path, dummy)
            return X.copy(), y, feats
        df, y, feats, _ = get_triage_data_and_pipeline(os.path.join(data_dir, "triage.csv"), dummy)
        arr = TriageFeatureExtractor().transform(df)
        return pd.DataFrame(arr, columns=feats), y, feats
    raise ValueError(f"Unknown dataset_id: {dataset_id}")


def build_adapter_pipeline(adapter, classifier) -> Pipeline:
    """
    Generic, dataset-agnostic pipeline builder driven purely by a ConfigDrivenDiseaseAdapter (§2.2).
    """
    pre_cfg = adapter.cfg.get("preprocessing", {})
    return _build_steps(
        cleaner_step=None,
        classifier=classifier,
        filter_high_missing=bool(pre_cfg.get("filter_high_missing", False)),
        max_missing_fraction=float(pre_cfg.get("max_missing_fraction", 0.25)),
        add_indicator=bool(pre_cfg.get("add_missing_indicator", False)),
        include_scaler=True,
    )

