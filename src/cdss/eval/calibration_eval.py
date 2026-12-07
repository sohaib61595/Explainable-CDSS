"""Calibration reliability slope, intercept & ECE wrappers (`cdss.eval.calibration_eval`, L4, §4).

Purpose:
    Re-exports `calibration_curve_bins`, `calibration_slope_intercept`, and `expected_calibration_error`.
Why:
    Implements Gencer (2026) calibration diagnostics without test-fold fitting leakage.
"""

from src.models.calibration_and_dca import (
    calibration_curve_bins,
    calibration_slope_intercept,
    expected_calibration_error,
)

__all__ = ["calibration_curve_bins", "calibration_slope_intercept", "expected_calibration_error"]
