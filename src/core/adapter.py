"""
Plug-in DatasetAdapter Architecture (§2.2):
  load_raw() -> clean_stateless() -> validate_schema (Pandera) -> target extraction
  -> leakage deny-list enforcement -> clinical-expectation table -> UI form metadata.
Adding a new disease requires only dropping one YAML spec under configs/diseases/*.yaml
(and optionally registering a custom cleaner if a raw source needs custom parsing).
"""

import os
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple
import yaml
import numpy as np
import pandas as pd
import pandera.pandas as pa
from pydantic import BaseModel, Field


class ClinicalExpectation(BaseModel):
    """Expected clinical direction for post-training sanity checking (§6 P7.6)."""
    feature: str
    expected_direction: str  # "higher_risk_when_higher" | "higher_risk_when_lower"
    clinical_rationale: str


class InputFieldMeta(BaseModel):
    """Metadata driving dynamic UI form generation (§2.2.4)."""
    key: str
    canonical_field: str
    field_type: str  # "float" | "int" | "binary" | "category"
    unit: str
    valid_range: List[float] = Field(min_length=2, max_length=2)
    default_value: Any
    label_en: str
    label_ur: str
    group: str
    category_options: Optional[List[str]] = None


class DatasetAdapter(ABC):
    """Base plug-in adapter interface for any clinical cohort."""

    disease_id: str
    display_name: str
    display_name_ur: str
    icd10_reference: str
    organ_system: str
    category: str
    acuity_tier: int
    leakage_deny_list: List[str]
    clinical_expectations: List[ClinicalExpectation]
    input_form_metadata: List[InputFieldMeta]

    @abstractmethod
    def load_raw(self) -> pd.DataFrame:
        pass

    @abstractmethod
    def clean_stateless(self, df_raw: pd.DataFrame) -> pd.DataFrame:
        pass

    @abstractmethod
    def extract_target(self, df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, np.ndarray]:
        pass

    @abstractmethod
    def validate_schema(self, df_features: pd.DataFrame) -> pd.DataFrame:
        pass

    def assert_no_leakage_columns(self, feature_cols: List[str]) -> None:
        forbidden = {c.lower() for c in self.leakage_deny_list}
        leaks = [c for c in feature_cols if c.lower() in forbidden]
        if leaks:
            raise ValueError(f"Leakage deny-list violation in {self.disease_id}: {leaks}")


def _clean_str(val: Any) -> Any:
    if pd.isna(val):
        return np.nan
    s = str(val).strip().lower()
    if s in {"", "?", "nan", "none", "null"}:
        return np.nan
    return re.sub(r"[\t\r\n]", "", s)


class ConfigDrivenDiseaseAdapter(DatasetAdapter):
    """
    Dataset-agnostic plug-in adapter parameterized cleanly by a single YAML file under configs/diseases/.
    Supports Pandera schema verification, leakage deny-list guards, clinical expectation checks,
    and dynamic EN/UR UI metadata export.
    """

    CKD_BINARY_MAP = {
        "yes": 1.0, "no": 0.0,
        "normal": 1.0, "abnormal": 0.0,
        "present": 1.0, "notpresent": 0.0,
        "good": 1.0, "poor": 0.0,
    }
    DM_BINARY_MAP = {"yes": 1.0, "no": 0.0, "male": 1.0, "female": 0.0}

    def __init__(self, yaml_path: str, base_dir: Optional[str] = None):
        self.yaml_path = yaml_path
        if base_dir is None:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        self.base_dir = base_dir

        with open(yaml_path, "r", encoding="utf-8") as f:
            self.cfg: Dict[str, Any] = yaml.safe_load(f)

        self.disease_id = str(self.cfg["disease_id"])
        self.display_name = str(self.cfg["display_name"])
        self.display_name_ur = str(self.cfg.get("display_name_ur", self.display_name))
        self.icd10_reference = str(self.cfg.get("icd10_reference", "TODO-VERIFY"))
        self.organ_system = str(self.cfg.get("organ_system", "General"))
        self.category = str(self.cfg.get("category", "systemic"))
        self.acuity_tier = int(self.cfg.get("acuity_tier", 3))
        self.leakage_deny_list = list(self.cfg["data_source"].get("leakage_deny_list", []))
        self.clinical_expectations = [
            ClinicalExpectation(**item) for item in self.cfg.get("clinical_expectations", [])
        ]
        self.input_form_metadata = [
            InputFieldMeta(**item) for item in self.cfg.get("input_form_metadata", [])
        ]

    def load_raw(self) -> pd.DataFrame:
        rel_path = self.cfg["data_source"]["filepath"]
        abs_path = rel_path if os.path.isabs(rel_path) else os.path.join(self.base_dir, rel_path)
        if abs_path.lower().endswith(".parquet"):
            import pyarrow.parquet as pq
            from src.data.preprocessing import YALE_TRIAGE_RAW_COLUMNS

            avail = {f.name for f in pq.ParquetFile(abs_path).schema_arrow}
            cols = [c for c in YALE_TRIAGE_RAW_COLUMNS if c in avail]
            return pd.read_parquet(abs_path, columns=cols if cols else None)
        has_header = bool(self.cfg["data_source"].get("has_header", True))
        if has_header:
            df = pd.read_csv(abs_path)
            df.columns = [str(c).strip() for c in df.columns]
            return df
        return pd.read_csv(abs_path, header=None)

    def extract_target(self, df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, np.ndarray]:
        ds_cfg = self.cfg["data_source"]
        cleaner = self.cfg["preprocessing"]["cleaner_type"]

        if cleaner == "yale_hong2018_triage":
            from src.data.preprocessing import YALE_TRIAGE_VITAL_COLUMNS

            esi_num = pd.to_numeric(df_raw["esi"].astype(str), errors="coerce")
            mask = esi_num.notnull()
            if ds_cfg.get("cohort_filter") == "complete_6_triage_vitals":
                vcols = [c for c in YALE_TRIAGE_VITAL_COLUMNS if c in df_raw.columns]
                if vcols:
                    mask = mask & df_raw[vcols].notna().all(axis=1)
            df_valid = df_raw.loc[mask].copy().reset_index(drop=True)
            y = (esi_num.loc[mask].values <= 2.0).astype(int)
            return df_valid, y

        if cleaner == "triage_extractor":
            acuity = pd.to_numeric(df_raw.iloc[:, 9], errors="coerce")
            valid_idx = acuity.notnull()
            df_valid = df_raw.loc[valid_idx].copy()
            y = (acuity.loc[valid_idx] <= 2.0).astype(int).values
            return df_valid, y

        target_col = ds_cfg["target_column"]
        # Case-insensitive column match
        col_match = next(c for c in df_raw.columns if c.lower() == target_col.lower())
        if "target_mapping" in ds_cfg:
            mapping = {str(k).lower(): int(v) for k, v in ds_cfg["target_mapping"].items()}
            series = df_raw[col_match].apply(_clean_str).map(mapping)
            valid_idx = series.notnull()
            return df_raw.loc[valid_idx].copy(), series.loc[valid_idx].astype(int).values

        series = pd.to_numeric(df_raw[col_match], errors="coerce")
        valid_idx = series.notnull()
        return df_raw.loc[valid_idx].copy(), series.loc[valid_idx].astype(int).values

    def clean_stateless(self, df_valid: pd.DataFrame) -> pd.DataFrame:
        cleaner = self.cfg["preprocessing"]["cleaner_type"]
        if cleaner == "yale_hong2018_triage":
            from src.data.preprocessing import _extract_yale_triage_frame

            return _extract_yale_triage_frame(df_valid)
        if cleaner == "triage_extractor":
            out = pd.DataFrame(index=df_valid.index)
            out["temperature"] = pd.to_numeric(df_valid.iloc[:, 2], errors="coerce")
            out["heartrate"] = pd.to_numeric(df_valid.iloc[:, 3], errors="coerce")
            out["resprate"] = pd.to_numeric(df_valid.iloc[:, 4], errors="coerce")
            out["o2sat"] = pd.to_numeric(df_valid.iloc[:, 5], errors="coerce")
            out["sbp"] = pd.to_numeric(df_valid.iloc[:, 6], errors="coerce")
            out["dbp"] = pd.to_numeric(df_valid.iloc[:, 7], errors="coerce")

            def parse_pain(v: Any) -> float:
                if pd.isna(v):
                    return np.nan
                s = str(v).strip().lower()
                try:
                    return float(np.clip(float(s), 0.0, 10.0))
                except Exception:
                    if "severe" in s or "crit" in s:
                        return 9.0
                    if "mod" in s:
                        return 5.0
                    if "mild" in s:
                        return 2.0
                    return np.nan

            out["pain_score"] = df_valid.iloc[:, 8].apply(parse_pain)
            cc = df_valid.iloc[:, 10].fillna("").astype(str).str.lower()
            out["cc_chest_pain"] = cc.apply(lambda s: 1.0 if ("chest" in s or "cp" in s or "angina" in s) else 0.0)
            out["cc_dyspnea"] = cc.apply(lambda s: 1.0 if ("sob" in s or "dyspnea" in s or "breath" in s) else 0.0)
            out["cc_abd_pain"] = cc.apply(lambda s: 1.0 if ("abd" in s or "stomach" in s) else 0.0)
            out["cc_altered_mental"] = cc.apply(lambda s: 1.0 if ("mental" in s or "confus" in s or "stroke" in s) else 0.0)
            out["cc_trauma"] = cc.apply(lambda s: 1.0 if ("fall" in s or "trauma" in s or "mvc" in s) else 0.0)
            return out

        deny = {c.lower() for c in self.leakage_deny_list}
        feat_cols = [c for c in df_valid.columns if c.lower() not in deny]
        self.assert_no_leakage_columns(feat_cols)
        out = df_valid[feat_cols].copy()

        if cleaner == "ckd_cleaner":
            for col in out.columns:
                if out[col].dtype == object:
                    cleaned = out[col].apply(_clean_str)
                    mapped = cleaned.map(self.CKD_BINARY_MAP)
                    out[col] = mapped if mapped.notnull().sum() > 0.3 * max(len(out), 1) else pd.to_numeric(cleaned, errors="coerce")
                else:
                    out[col] = pd.to_numeric(out[col], errors="coerce")
        elif cleaner == "diabetes_encoder":
            out.columns = [c.lower() for c in out.columns]
            for col in out.columns:
                if col != "age":
                    out[col] = out[col].apply(_clean_str).map(self.DM_BINARY_MAP)
                else:
                    out[col] = pd.to_numeric(out[col], errors="coerce")
        else:
            out.columns = [c.lower() for c in out.columns]
            for col in out.columns:
                out[col] = pd.to_numeric(out[col], errors="coerce")
        return out

    def validate_schema(self, df_features: pd.DataFrame) -> pd.DataFrame:
        """
        Pandera schema validation (§2.3): confirms every cleaned feature column is float-compatible
        (nullable) with zero leaked target/ID columns.
        """
        self.assert_no_leakage_columns(list(df_features.columns))
        cols_schema = {
            str(col): pa.Column(float, nullable=True, coerce=True)
            for col in df_features.columns
        }
        schema = pa.DataFrameSchema(cols_schema, strict=True, coerce=True)
        return schema.validate(df_features)

    def load_and_prepare(self) -> Tuple[pd.DataFrame, np.ndarray]:
        df_raw = self.load_raw()
        df_valid, y = self.extract_target(df_raw)
        df_clean = self.clean_stateless(df_valid)
        df_validated = self.validate_schema(df_clean)
        return df_validated, y

    def to_ui_metadata(self) -> Dict[str, Any]:
        """Exports JSON-serializable adapter schema for dynamic UI form generation (§2.2.4)."""
        return {
            "disease_id": self.disease_id,
            "display_name": self.display_name,
            "display_name_ur": self.display_name_ur,
            "icd10_reference": self.icd10_reference,
            "organ_system": self.organ_system,
            "category": self.category,
            "acuity_tier": self.acuity_tier,
            "leakage_deny_list": self.leakage_deny_list,
            "honest_expected_range": self.cfg.get("honest_expected_range", {}),
            "clinical_expectations": [e.model_dump() for e in self.clinical_expectations],
            "input_form_metadata": [f.model_dump() for f in self.input_form_metadata],
        }
