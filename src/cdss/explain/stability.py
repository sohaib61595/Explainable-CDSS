"""Gaussian-noise explanation & prediction stability wrapper (`cdss.explain.stability`, L8, §4).

Purpose:
    Re-exports `run_gaussian_noise_audit` testing Top-3 SHAP stability under sensor/lab jitter.
Why:
    Satisfies L8 noise-perturbation robustness auditing (`Schwarz 2025`).
"""

from src.audit.robustness_and_bias import run_gaussian_noise_audit

__all__ = ["run_gaussian_noise_audit"]
