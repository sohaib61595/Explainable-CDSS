"""Stateless clinical derived calculations (`cdss.features.clinical_derived`, §2.1, §3.3, §4).

Purpose:
    Provides validated race-free 2021 CKD-EPI eGFR calculation with explicit missing-sex refusal guard.
Why:
    Allows point-of-care renal staging in UI while forbidding sex fabrication on Apollo CKD (`D-011`).
"""

from typing import Optional

from ml_pipeline.cdss_engine import calculate_egfr


def compute_ckd_epi_2021_egfr(creatinine_mg_dl: float, age_years: float, sex: Optional[str]) -> float:
    """Compute race-free 2021 CKD-EPI eGFR strictly when biological `sex` is explicitly observed.

    Purpose:
        Estimates glomerular filtration rate deterministically from age, sex, and serum creatinine.
    Why:
        Enforces §3.3e: never fabricate eGFR when `sex` is absent in clinical datasets like Apollo CKD.

    Args:
        creatinine_mg_dl: Serum creatinine in `mg/dL` (`> 0`).
        age_years: Patient age in years (`> 0`).
        sex: Biological sex string (`"Male"`/`"Female"` or `"M"`/`"F"`).

    Returns:
        Estimated GFR in `mL/min/1.73m²` rounded to 1 decimal place.

    Raises:
        ValueError: If `sex` is `None` or empty, or if `creatinine_mg_dl <= 0` or `age_years <= 0`.

    Example:
        >>> compute_ckd_epi_2021_egfr(1.2, 55, "Male")
        67.7
    """
    if not sex or not str(sex).strip():
        raise ValueError("Biological sex is required to compute CKD-EPI eGFR without fabrication (§3.3e).")
    if creatinine_mg_dl <= 0 or age_years <= 0:
        raise ValueError("Creatinine and age must be strictly positive.")
    is_female = str(sex).strip().lower() in {"female", "f"}
    return calculate_egfr(creatinine_mg_dl, age_years, is_female)
