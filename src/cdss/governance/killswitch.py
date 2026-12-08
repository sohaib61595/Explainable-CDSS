"""Safety kill-switch, model hash verification & OOD fallback controller (`cdss.governance.killswitch`, L8, P9).

Purpose:
    Enforces config + runtime per-module feature flags plus three automatic safety fallbacks:
      (a) input compliance gate failure,
      (b) out-of-distribution detection (per-feature physiological range + Mahalanobis distance
          + IsolationForest anomaly flag), and
      (c) SHA-256 model integrity hash mismatch,
    displaying `"model unavailable/insufficient data — use clinical judgement"` whenever suppressed.
Why:
    Prevents unsafe risk scores when data, models, or training-distribution assumptions break (Schwarz 2025).
"""

import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from sklearn.ensemble import IsolationForest

from cdss.config import get_global_config
from cdss.data.schema import FeatureSpec
from src.audit.kill_switch import KillSwitchController
from src.data.missingness import check_data_compliance

FALLBACK_USER_MESSAGE: str = "model unavailable/insufficient data — use clinical judgement"


def compute_file_sha256(path: Path) -> str:
    """Compute hex SHA-256 checksum of an artifact file cleanly in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


class TrainingDistributionGuard:
    """Per-feature valid bounds + regularized Mahalanobis + IsolationForest OOD guard."""

    def __init__(
        self,
        mahalanobis_quantile: float = 0.995,
        contamination: float = 0.02,
        seed: int = 42,
    ) -> None:
        self.mahalanobis_quantile = float(mahalanobis_quantile)
        self.contamination = float(contamination)
        self.seed = int(seed)
        self.feature_names: List[str] = []
        self.min_bounds: np.ndarray = np.array([])
        self.max_bounds: np.ndarray = np.array([])
        self.mean_vec: np.ndarray = np.array([])
        self.inv_cov: np.ndarray = np.array([])
        self.mahalanobis_threshold: float = 0.0
        self.iso_forest: Optional[IsolationForest] = None

    def fit(
        self,
        X_train: np.ndarray,
        feature_names: Sequence[str],
        feature_specs: Optional[Sequence[FeatureSpec]] = None,
    ) -> "TrainingDistributionGuard":
        """Fit training-fold distribution bounds, Mahalanobis threshold, and IsolationForest."""
        X_arr = np.asarray(X_train, dtype=float)
        if X_arr.ndim != 2 or X_arr.shape[0] < 5:
            raise ValueError("Need at least 5 training rows to fit OOD guard.")
        n_feats = X_arr.shape[1]
        self.feature_names = [str(f) for f in feature_names]
        spec_map = {s.name: s for s in (feature_specs or [])}

        mins = np.full(n_feats, -np.inf, dtype=float)
        maxs = np.full(n_feats, np.inf, dtype=float)
        for j, fname in enumerate(self.feature_names):
            sp = spec_map.get(fname)
            if sp is not None:
                if sp.valid_min is not None:
                    mins[j] = float(sp.valid_min)
                if sp.valid_max is not None:
                    maxs[j] = float(sp.valid_max)
            else:
                q01, q99 = np.nanpercentile(X_arr[:, j], [1, 99])
                span = max(float(q99 - q01), 1.0)
                mins[j] = float(np.nanmin(X_arr[:, j]) - 2.0 * span)
                maxs[j] = float(np.nanmax(X_arr[:, j]) + 2.0 * span)
        self.min_bounds = mins
        self.max_bounds = maxs

        self.mean_vec = np.mean(X_arr, axis=0)
        cov = np.cov(X_arr, rowvar=False)
        if np.ndim(cov) == 0:
            cov = np.array([[float(cov)]], dtype=float)
        # Regularize covariance diagonal to guarantee invertibility with collinear/binary features
        reg_cov = cov + np.eye(n_feats, dtype=float) * 1e-4
        self.inv_cov = np.linalg.pinv(reg_cov)

        dists = self._mahalanobis_batch(X_arr)
        self.mahalanobis_threshold = float(np.quantile(dists, self.mahalanobis_quantile)) * 1.25

        self.iso_forest = IsolationForest(
            n_estimators=50,
            contamination=self.contamination,
            random_state=self.seed,
        )
        self.iso_forest.fit(X_arr)
        return self

    def _mahalanobis_batch(self, X_arr: np.ndarray) -> np.ndarray:
        diffs = X_arr - self.mean_vec
        quad = np.einsum("ij,jk,ik->i", diffs, self.inv_cov, diffs)
        return np.sqrt(np.maximum(quad, 0.0))

    def check_ood(self, x_row: np.ndarray) -> Dict[str, Any]:
        """Evaluate range violations, Mahalanobis distance, and IsolationForest anomaly flag."""
        if self.iso_forest is None:
            raise RuntimeError("TrainingDistributionGuard must be fitted before check_ood().")
        vec = np.asarray(x_row, dtype=float).ravel()
        if len(vec) != len(self.feature_names):
            raise ValueError(f"Expected vector of length {len(self.feature_names)}; got {len(vec)}.")

        range_violations: List[str] = []
        for j, val in enumerate(vec):
            if not np.isfinite(val) or val < self.min_bounds[j] or val > self.max_bounds[j]:
                range_violations.append(
                    f"{self.feature_names[j]}={val} outside [{self.min_bounds[j]}, {self.max_bounds[j]}]"
                )

        maha = float(self._mahalanobis_batch(vec.reshape(1, -1))[0])
        maha_flag = maha > self.mahalanobis_threshold
        iso_pred = int(self.iso_forest.predict(vec.reshape(1, -1))[0])
        iso_flag = iso_pred == -1

        # Trigger OOD when hard range fails OR both multivariate criteria agree
        ood_detected = bool(range_violations or (maha_flag and iso_flag))
        return {
            "in_distribution": not ood_detected,
            "ood_detected": ood_detected,
            "range_violations": range_violations,
            "mahalanobis_distance": round(maha, 4),
            "mahalanobis_threshold": round(self.mahalanobis_threshold, 4),
            "mahalanobis_exceeded": bool(maha_flag),
            "isolation_forest_anomaly": bool(iso_flag),
        }


class GovernanceKillSwitch:
    """Config + runtime feature-flag, compliance, OOD, and model-integrity fallback gate."""

    def __init__(self, runtime_disabled_modules: Optional[Dict[str, bool]] = None) -> None:
        cfg_gov = dict(get_global_config().get("governance", {}))
        cfg_flags = dict(cfg_gov.get("disabled_modules", {}))
        self.disabled_modules: Dict[str, bool] = {str(k): bool(v) for k, v in cfg_flags.items()}
        for mk, mv in (runtime_disabled_modules or {}).items():
            self.disabled_modules[str(mk)] = bool(mv)
        self.fallback_message = str(cfg_gov.get("fallback_message", FALLBACK_USER_MESSAGE))

    def disable_module(self, module_key: str) -> None:
        """Disable a disease module at runtime."""
        self.disabled_modules[str(module_key)] = True

    def enable_module(self, module_key: str) -> None:
        """Enable a previously disabled module at runtime."""
        self.disabled_modules[str(module_key)] = False

    def evaluate_gate(
        self,
        *,
        module_key: str,
        patient_record: Dict[str, Any],
        model_path: Optional[Path] = None,
        expected_model_sha256: Optional[str] = None,
        ood_guard: Optional[TrainingDistributionGuard] = None,
        feature_vector: Optional[np.ndarray] = None,
        manual_override: bool = False,
    ) -> Dict[str, Any]:
        """Evaluate feature flag, manual kill-switch, compliance, OOD, and SHA-256 model integrity."""
        reasons: List[str] = []

        if self.disabled_modules.get(str(module_key), False):
            reasons.append(f"Module '{module_key}' disabled via feature flag.")
        if manual_override or bool(patient_record.get("killSwitchActive", False)):
            reasons.append("Manual clinician safety kill-switch engaged.")

        compliance = check_data_compliance(patient_record)
        if not compliance["compliant"]:
            reasons.extend(compliance["warnings"])

        ood_info: Optional[Dict[str, Any]] = None
        if ood_guard is not None and feature_vector is not None:
            ood_info = ood_guard.check_ood(feature_vector)
            if ood_info["ood_detected"]:
                reasons.append(
                    f"Input out of training distribution (mahalanobis={ood_info['mahalanobis_distance']}, "
                    f"range_violations={len(ood_info['range_violations'])})."
                )

        hash_verified = True
        if model_path is not None and expected_model_sha256 is not None:
            if not model_path.exists():
                hash_verified = False
                reasons.append(f"Model artifact missing at {model_path}.")
            else:
                actual_hash = compute_file_sha256(model_path)
                if actual_hash.lower() != str(expected_model_sha256).strip().lower():
                    hash_verified = False
                    reasons.append("Model integrity SHA-256 hash mismatch.")

        triggered = len(reasons) > 0
        return {
            "module_key": str(module_key),
            "safe_fallback_active": triggered,
            "ml_inference_allowed": not triggered,
            "status": "SAFE_FALLBACK_ACTIVE" if triggered else "COMPLIANT",
            "user_message": self.fallback_message if triggered else "OK",
            "trigger_reasons": reasons,
            "compliance": compliance,
            "ood_check": ood_info,
            "model_integrity_verified": hash_verified,
        }


__all__ = [
    "FALLBACK_USER_MESSAGE",
    "GovernanceKillSwitch",
    "KillSwitchController",
    "TrainingDistributionGuard",
    "compute_file_sha256",
]
