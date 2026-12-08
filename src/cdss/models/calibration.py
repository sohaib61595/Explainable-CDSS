"""Out-of-fold probability calibration & Bayes prior-shift adjustment (`cdss.models.calibration`, L4, §3.2a, P5).

Purpose:
    Implements fold-isolated probability calibration (`sigmoid`/Platt default for n < 1000,
    `isotonic` guarded to n >= 1000 except explicit ablations, and `temperature` logit scaling)
    strictly using out-of-fold training predictions without test-fold contamination.
Why:
    Addresses L4 miscalibration (Gencer 2026) while preventing small-sample overfitting from isotonic steps.
"""

from typing import Any, Callable, Optional

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.calibration import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss

from ml_pipeline.cdss_engine import DIABETES_TRAIN_PREVALENCE, adjust_probability_prior_shift
from src.models.calibration_and_dca import calibration_slope_intercept, expected_calibration_error


class OutOfFoldCalibrator(BaseEstimator):
    """Post-hoc binary probability calibrator fitted strictly on inner OOF probabilities.

    Args:
        method: `"sigmoid"` (Platt scaling), `"isotonic"`, or `"temperature"`.
        min_isotonic_samples: Safety guard requiring >= 1000 samples before allowing isotonic fit.
        allow_small_isotonic_ablation: Explicit override used solely inside P6 ablation studies.
    """

    def __init__(
        self,
        method: str = "sigmoid",
        min_isotonic_samples: int = 1000,
        allow_small_isotonic_ablation: bool = False,
    ) -> None:
        if method not in {"sigmoid", "isotonic", "temperature"}:
            raise ValueError(f"Unsupported calibration method '{method}'.")
        self.method = method
        self.min_isotonic_samples = int(min_isotonic_samples)
        self.allow_small_isotonic_ablation = bool(allow_small_isotonic_ablation)
        self.platt_: Optional[LogisticRegression] = None
        self.isotonic_: Optional[IsotonicRegression] = None
        self.temperature_: float = 1.0

    @staticmethod
    def _to_logits(probs: np.ndarray) -> np.ndarray:
        clipped = np.clip(np.asarray(probs, dtype=float), 1e-6, 1.0 - 1e-6)
        return np.log(clipped / (1.0 - clipped))

    @staticmethod
    def _from_logits(logits: np.ndarray) -> np.ndarray:
        arr = np.clip(np.asarray(logits, dtype=float), -40.0, 40.0)
        return 1.0 / (1.0 + np.exp(-arr))

    def fit(self, y_true_oof: np.ndarray, y_prob_oof: np.ndarray) -> "OutOfFoldCalibrator":
        y_arr = np.asarray(y_true_oof, dtype=int)
        p_arr = np.clip(np.asarray(y_prob_oof, dtype=float), 1e-6, 1.0 - 1e-6)
        if len(np.unique(y_arr)) < 2:
            return self

        if self.method == "isotonic":
            if len(y_arr) < self.min_isotonic_samples and not self.allow_small_isotonic_ablation:
                raise ValueError(
                    f"Isotonic calibration requires >= {self.min_isotonic_samples} samples to avoid "
                    f"small-data overfitting (got {len(y_arr)}); use 'sigmoid' or 'temperature'."
                )
            iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
            iso.fit(p_arr, y_arr)
            self.isotonic_ = iso
            return self

        logits = self._to_logits(p_arr)
        if self.method == "temperature":

            def _loss(temp: float) -> float:
                cal_p = self._from_logits(logits / max(temp, 1e-3))
                return float(log_loss(y_arr, cal_p))

            res = minimize_scalar(_loss, bounds=(0.1, 10.0), method="bounded")
            self.temperature_ = float(res.x)
            return self

        lr = LogisticRegression(C=1e6, solver="lbfgs", max_iter=1000)
        lr.fit(logits.reshape(-1, 1), y_arr)
        self.platt_ = lr
        return self

    def transform(self, probs: np.ndarray) -> np.ndarray:
        p_arr = np.clip(np.asarray(probs, dtype=float), 1e-6, 1.0 - 1e-6)
        if self.method == "isotonic" and self.isotonic_ is not None:
            return np.clip(self.isotonic_.predict(p_arr), 1e-6, 1.0 - 1e-6)
        logits = self._to_logits(p_arr)
        if self.method == "temperature":
            return self._from_logits(logits / max(self.temperature_, 1e-3))
        if self.platt_ is not None:
            return np.clip(self.platt_.predict_proba(logits.reshape(-1, 1))[:, 1], 1e-6, 1.0 - 1e-6)
        return p_arr


class CalibratedPipelineWrapper(BaseEstimator, ClassifierMixin):
    """Combines a fitted base sklearn Pipeline with an inner-CV fitted `OutOfFoldCalibrator`."""

    def __init__(self, base_pipeline: Any, calibrator: OutOfFoldCalibrator) -> None:
        self.base_pipeline = base_pipeline
        self.calibrator = calibrator
        self.classes_ = np.array([0, 1])

    def fit(self, X: Any, y: np.ndarray) -> "CalibratedPipelineWrapper":
        return self

    def predict_proba(self, X: Any) -> np.ndarray:
        raw_pos = self.base_pipeline.predict_proba(X)[:, 1]
        cal_pos = np.clip(self.calibrator.transform(raw_pos), 0.0, 1.0)
        return np.column_stack([1.0 - cal_pos, cal_pos])

    def predict(self, X: Any) -> np.ndarray:
        probs = self.predict_proba(X)[:, 1]
        return (probs >= 0.5).astype(int)


def fit_oof_calibrated_pipeline(
    pipeline_factory: Callable[[], Any],
    X_train: Any,
    y_train: np.ndarray,
    inner_cv: Any,
    groups_train: Optional[np.ndarray] = None,
    method: str = "sigmoid",
    allow_small_isotonic_ablation: bool = False,
) -> CalibratedPipelineWrapper:
    """Fit inner-CV OOF calibrator cleanly inside `X_train`, then refit base pipeline on full `X_train`."""
    y_arr = np.asarray(y_train, dtype=int)
    oof_raw = np.zeros(len(y_arr), dtype=float)
    oof_cnt = np.zeros(len(y_arr), dtype=float)

    splitter_args = (X_train, y_arr, groups_train) if groups_train is not None else (X_train, y_arr)
    for tr_i, val_i in inner_cv.split(*splitter_args):
        if len(np.unique(y_arr[tr_i])) < 2:
            oof_raw[val_i] += float(np.mean(y_arr[tr_i]))
            oof_cnt[val_i] += 1.0
            continue
        fold_pipe = pipeline_factory()
        fold_pipe.fit(X_train.iloc[tr_i] if hasattr(X_train, "iloc") else X_train[tr_i], y_arr[tr_i])
        probs = fold_pipe.predict_proba(X_train.iloc[val_i] if hasattr(X_train, "iloc") else X_train[val_i])[
            :, 1
        ]
        oof_raw[val_i] += probs
        oof_cnt[val_i] += 1.0

    oof_probs = oof_raw / np.maximum(oof_cnt, 1.0)
    resolved_method = method
    if method == "isotonic" and len(y_arr) < 1000 and not allow_small_isotonic_ablation:
        resolved_method = "sigmoid"

    calibrator = OutOfFoldCalibrator(
        method=resolved_method,
        min_isotonic_samples=1000,
        allow_small_isotonic_ablation=allow_small_isotonic_ablation,
    ).fit(y_arr, oof_probs)

    final_pipe = pipeline_factory()
    final_pipe.fit(X_train, y_arr)
    return CalibratedPipelineWrapper(base_pipeline=final_pipe, calibrator=calibrator)


__all__ = [
    "CalibratedPipelineWrapper",
    "DIABETES_TRAIN_PREVALENCE",
    "OutOfFoldCalibrator",
    "adjust_probability_prior_shift",
    "calibration_slope_intercept",
    "expected_calibration_error",
    "fit_oof_calibrated_pipeline",
]
