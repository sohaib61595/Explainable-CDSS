"""Stateless clinically derived physiological & renal biomarkers (`cdss.features.clinical_derived`, §2.1, §3.3, §4, P4).

Purpose:
    Computes strictly verified clinical equations ONLY when every required biological input is present:
      1. Shock Index (`HR / SBP`; Allgöwer & Burri 1967, Dtsch Med Wochenschr 92:1947-1950).
      2. Pulse Pressure (`SBP - DBP`) & Resting Mean Arterial Pressure (`DBP + (SBP - DBP) / 3`).
      3. BUN:Creatinine ratio (computed ONLY when explicit `bun` in mg/dL & serum creatinine exist;
         never inferred ambiguously from Apollo CKD `bu` / blood urea -> marked TODO-VERIFY).
      4. 2021 Race-Free CKD-EPI eGFR (Inker et al., NEJM 2021, DOI: 10.1056/NEJMoa2102953) — computed
         ONLY when `age`, biological `sex`, and serum creatinine ALL exist (HF: yes; CKD: no, guarded).
      5. Adult non-pregnant WHO Anaemia flag (WHO/NMH/NHD/MNM/11.1 2011 thresholds: Hb < 13.0 g/dL males,
         < 12.0 g/dL females; pregnancy/altitude thresholds marked TODO-VERIFY) — computed ONLY when BOTH
         hemoglobin and `sex` exist (CKD: no because sex is missing).
Why:
    Prevents fabricating demographic constants or unit-ambiguous clinical indices across disjoint datasets.
"""

from typing import List, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from ml_pipeline.cdss_engine import calculate_egfr


def compute_ckd_epi_2021_egfr(creatinine_mg_dl: float, age_years: float, sex: Optional[str]) -> float:
    """Compute race-free 2021 CKD-EPI eGFR strictly when biological `sex` is explicitly observed.

    Source:
        Inker et al., N Engl J Med 2021;385:1737-1749 (DOI: 10.1056/NEJMoa2102953).
    Raises:
        ValueError: If `sex` is missing, or if `creatinine_mg_dl <= 0` or `age_years <= 0`.
    """
    if sex is None or (isinstance(sex, str) and not sex.strip()):
        raise ValueError("Biological sex is required to compute CKD-EPI eGFR without fabrication (§3.3e).")
    if creatinine_mg_dl <= 0 or age_years <= 0:
        raise ValueError("Creatinine and age must be strictly positive.")
    s = str(sex).strip().lower()
    is_female = s in {"female", "f", "0.0", "0"}
    return calculate_egfr(creatinine_mg_dl, age_years, is_female)


def compute_shock_index(hr_bpm: float, sbp_mmhg: float) -> float:
    """Compute bedside Shock Index (`HR / SBP`; Allgöwer & Burri 1967)."""
    if sbp_mmhg <= 0:
        raise ValueError("Systolic BP must be > 0 to compute Shock Index.")
    return round(float(hr_bpm) / float(sbp_mmhg), 4)


def compute_pulse_pressure(sbp_mmhg: float, dbp_mmhg: float) -> float:
    """Compute arterial Pulse Pressure (`SBP - DBP` in mmHg)."""
    return round(float(sbp_mmhg) - float(dbp_mmhg), 4)


def compute_mean_arterial_pressure(sbp_mmhg: float, dbp_mmhg: float) -> float:
    """Compute resting Mean Arterial Pressure (`DBP + (SBP - DBP) / 3` in mmHg)."""
    return round(float(dbp_mmhg) + (float(sbp_mmhg) - float(dbp_mmhg)) / 3.0, 4)


def compute_bun_creatinine_ratio(bun_mg_dl: float, creatinine_mg_dl: float) -> float:
    """Compute BUN:Creatinine ratio (`BUN / SCr`). Never invoke on ambiguous urea (`bu`) columns (TODO-VERIFY)."""
    if creatinine_mg_dl <= 0:
        raise ValueError("Creatinine must be > 0 for BUN:Creatinine ratio.")
    return round(float(bun_mg_dl) / float(creatinine_mg_dl), 4)


def compute_who_anaemia_flag(hb_g_dl: float, sex: Optional[str]) -> int:
    """Adult non-pregnant WHO (2011) anaemia indicator: Hb < 13.0 (male) or Hb < 12.0 (non-pregnant female).

    Note:
        Pregnancy-specific (<11.0) and altitude corrections marked TODO-VERIFY; not shipped automatically.
    """
    if sex is None or (isinstance(sex, str) and not sex.strip()):
        raise ValueError("Biological sex is required for WHO adult hemoglobin cutoffs.")
    s = str(sex).strip().lower()
    threshold = 12.0 if s in {"female", "f", "0", "0.0"} else 13.0
    return int(float(hb_g_dl) < threshold)


class ClinicalDerivedTransformer(BaseEstimator, TransformerMixin):
    """Stateless transformer adding verified derived clinical columns ONLY when required inputs exist."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = bool(enabled)
        self.added_columns_: List[str] = []
        self.output_columns_: List[str] = []

    def fit(self, X: object, y: Optional[np.ndarray] = None) -> "ClinicalDerivedTransformer":
        df = X if isinstance(X, pd.DataFrame) else pd.DataFrame(X)
        out = self._compute(df)
        self.added_columns_ = [c for c in out.columns if c not in df.columns]
        self.output_columns_ = [str(c) for c in out.columns]
        return self

    def transform(self, X: object) -> pd.DataFrame:
        df = X.copy() if isinstance(X, pd.DataFrame) else pd.DataFrame(X).copy()
        return self._compute(df)

    def _compute(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        if not self.enabled:
            return out

        cols = {str(c).lower(): c for c in out.columns}
        hr_col = cols.get("heartrate") or cols.get("hr")
        sbp_col = cols.get("sbp") or cols.get("sys")
        dbp_col = cols.get("dbp") or cols.get("dia")
        age_col = cols.get("age")
        sex_col = cols.get("sex") or cols.get("gender")
        creat_col = cols.get("serum_creatinine") or cols.get("creatinine") or cols.get("sc")
        hb_col = cols.get("hemo") or cols.get("hb") or cols.get("hemoglobin")
        bun_col = cols.get("bun")  # Strictly 'bun', never ambiguous Apollo 'bu'

        if hr_col and sbp_col:
            hr_s = pd.to_numeric(out[hr_col], errors="coerce")
            sbp_s = pd.to_numeric(out[sbp_col], errors="coerce").replace(0.0, np.nan)
            out["shock_index"] = hr_s / sbp_s

        if sbp_col and dbp_col:
            sbp_s = pd.to_numeric(out[sbp_col], errors="coerce")
            dbp_s = pd.to_numeric(out[dbp_col], errors="coerce")
            out["pulse_pressure"] = sbp_s - dbp_s
            out["mean_arterial_pressure"] = dbp_s + (sbp_s - dbp_s) / 3.0

        if bun_col and creat_col:
            bun_s = pd.to_numeric(out[bun_col], errors="coerce")
            cr_s = pd.to_numeric(out[creat_col], errors="coerce").clip(lower=0.1)
            out["bun_creatinine_ratio"] = bun_s / cr_s

        if age_col and sex_col and creat_col:
            egfrs: List[float] = []
            for a_v, sx_v, cr_v in zip(out[age_col], out[sex_col], out[creat_col]):
                if pd.isna(a_v) or pd.isna(sx_v) or pd.isna(cr_v) or float(cr_v) <= 0 or float(a_v) <= 0:
                    egfrs.append(float("nan"))
                else:
                    # Heart Failure UCI encoding: sex=1 male, sex=0 female; support text too.
                    is_fem = str(sx_v).strip().lower() in {"0", "0.0", "female", "f"}
                    egfrs.append(calculate_egfr(float(cr_v), float(a_v), is_fem))
            out["egfr_ckd_epi_2021"] = egfrs

        if hb_col and sex_col:
            flags: List[float] = []
            for hb_v, sx_v in zip(out[hb_col], out[sex_col]):
                if pd.isna(hb_v) or pd.isna(sx_v):
                    flags.append(float("nan"))
                else:
                    thresh = 12.0 if str(sx_v).strip().lower() in {"0", "0.0", "female", "f"} else 13.0
                    flags.append(1.0 if float(hb_v) < thresh else 0.0)
            out["who_anaemia_flag"] = flags

        return out

    def get_feature_names_out(self, input_features: Optional[Sequence[str]] = None) -> np.ndarray:
        return np.asarray(self.output_columns_, dtype=object)


__all__ = [
    "ClinicalDerivedTransformer",
    "compute_bun_creatinine_ratio",
    "compute_ckd_epi_2021_egfr",
    "compute_mean_arterial_pressure",
    "compute_pulse_pressure",
    "compute_shock_index",
    "compute_who_anaemia_flag",
]
