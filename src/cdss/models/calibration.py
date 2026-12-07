"""Calibration metrics & Bayes prior-shift adjustment (`cdss.models.calibration`, L4, §3.2a, §4).

Purpose:
    Provides probability calibration utilities and log-odds prior-shift Bayes updating.
Why:
    Addresses L4 miscalibration (Gencer 2026) and §3.2 hospital prevalence shift (61.5% -> BHU prior).
"""

from ml_pipeline.cdss_engine import DIABETES_TRAIN_PREVALENCE, adjust_probability_prior_shift
from src.models.calibration_and_dca import calibration_slope_intercept, expected_calibration_error

__all__ = [
    "DIABETES_TRAIN_PREVALENCE",
    "adjust_probability_prior_shift",
    "calibration_slope_intercept",
    "expected_calibration_error",
]
