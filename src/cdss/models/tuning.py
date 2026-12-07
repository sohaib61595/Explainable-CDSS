"""Inner-CV bounded Optuna hyperparameter tuning wrapper (`cdss.models.tuning`, §2.3, §4).

Purpose:
    Re-exports `tune_spec_inner_cv` running Optuna strictly inside training folds.
Why:
    Prevents test-fold hyperparameter leakage while honoring D-003 (no target-chasing tuning).
"""

from src.core.model_spec import tune_spec_inner_cv

__all__ = ["tune_spec_inner_cv"]
