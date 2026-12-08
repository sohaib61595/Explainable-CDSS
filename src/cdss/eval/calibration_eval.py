"""Calibration reliability slope, intercept & equal-width ECE helpers (`cdss.eval.calibration_eval`, L4, §4, P6).

Purpose:
    Computes Brier score, Cox calibration slope/intercept, equal-width bin reliability diagrams,
    and documented ECE diagnostics without test-fold fitting leakage.
"""

from src.models.calibration_and_dca import (
    calibration_curve_bins,
    calibration_slope_intercept,
    expected_calibration_error,
)

__all__ = ["calibration_curve_bins", "calibration_slope_intercept", "expected_calibration_error"]
