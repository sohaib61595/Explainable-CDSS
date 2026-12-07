"""Decision-Curve Analysis (DCA) Net Benefit wrapper (`cdss.eval.dca`, L4, §4).

Purpose:
    Re-exports `compute_decision_curve` evaluating Net Benefit across clinical threshold bands.
Why:
    Demonstrates clinical utility superior to Treat-All and Treat-None baselines (`Gencer 2026`).
"""

from src.models.calibration_and_dca import compute_decision_curve

__all__ = ["compute_decision_curve"]
