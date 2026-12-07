"""Gaussian noise & MCAR dropout robustness wrappers (`cdss.eval.robustness`, L3, L8, §4).

Purpose:
    Re-exports `run_gaussian_noise_audit` and `run_missingness_stress_test`.
Why:
    Measures degradation under 10–75% missingness (`Nazar 2026`) and sensor noise (`Schwarz 2025`).
"""

from src.audit.robustness_and_bias import run_gaussian_noise_audit
from src.audit.stress_tests import run_missingness_stress_test

__all__ = ["run_gaussian_noise_audit", "run_missingness_stress_test"]
