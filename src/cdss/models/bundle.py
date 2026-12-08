"""Versioned model artifact & DiseaseModule directory bundler (`cdss.models.bundle`, §2.2, §4, P5).

Purpose:
    Saves and loads `models/<disease>/<version>/` complete P5 bundles (`model.joblib`,
    `thresholds.json`, `shap_background.npy`, `feature_specs.json`, `card.json`, `metrics.json`,
    `data_hash.txt`) plus `models/bundles/*_v2.5.0.joblib` (`DiseaseModule`).
Why:
    Provides bit-exact traceability across data SHA-256, config hash, git commit, library versions,
    thresholds, and SHAP background cohort samples.
"""

import hashlib
import importlib
import json
from pathlib import Path
import subprocess
from typing import Any, Dict, Sequence, Tuple

import joblib
import numpy as np

from cdss.config import CONFIGS_DIR, PROJECT_ROOT, get_global_config
from cdss.data.schema import FeatureSpec
from src.core.disease_module import DiseaseModule


def get_git_commit_short(root_dir: Path = PROJECT_ROOT) -> str:
    """Return short HEAD SHA commit string or `'nogit'` cleanly."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=str(root_dir), stderr=subprocess.DEVNULL
        )
        return out.decode("utf-8").strip() or "nogit"
    except Exception:
        return "nogit"


def compute_config_hash(configs_dir: Path = CONFIGS_DIR) -> str:
    """Compute stable SHA-256 digest over all YAML files under `configs/`."""
    h = hashlib.sha256()
    for path in sorted(configs_dir.rglob("*.yaml")):
        h.update(path.name.encode("utf-8"))
        h.update(path.read_bytes())
    return h.hexdigest()


def collect_library_versions() -> Dict[str, str]:
    """Record exact versions of core runtime ML libraries inside bundle metadata."""
    libs = [
        "numpy",
        "pandas",
        "scipy",
        "sklearn",
        "lightgbm",
        "xgboost",
        "catboost",
        "interpret",
        "shap",
        "optuna",
    ]
    versions: Dict[str, str] = {}
    for mod in libs:
        try:
            m = importlib.import_module(mod)
            versions[mod] = str(getattr(m, "__version__", "unknown"))
        except Exception:
            versions[mod] = "not_installed"
    return versions


def save_versioned_p5_bundle(
    disease_key: str,
    version: str,
    fitted_bundle_model: Any,
    thresholds: Dict[str, Any],
    shap_background: np.ndarray,
    feature_specs: Sequence[FeatureSpec],
    card_metadata: Dict[str, Any],
    metrics: Dict[str, Any],
    data_hash: str,
    root_dir: Path = PROJECT_ROOT,
) -> Path:
    """Write reproducible P5 bundle directory under `models/<disease_key>/<version>/`."""
    bundle_dir = root_dir / "models" / disease_key / version
    bundle_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(fitted_bundle_model, bundle_dir / "model.joblib")
    np.save(bundle_dir / "shap_background.npy", np.asarray(shap_background, dtype=float))
    (bundle_dir / "thresholds.json").write_text(json.dumps(thresholds, indent=2), encoding="utf-8")
    (bundle_dir / "feature_specs.json").write_text(
        json.dumps([s.model_dump() for s in feature_specs], indent=2), encoding="utf-8"
    )
    enriched_card = dict(card_metadata)
    enriched_card.update(
        {
            "data_sha256": data_hash,
            "git_commit": get_git_commit_short(root_dir),
            "config_sha256": compute_config_hash(root_dir / "configs"),
            "library_versions": collect_library_versions(),
            "risk_bands_config": get_global_config().get("risk_bands", {}),
        }
    )
    (bundle_dir / "card.json").write_text(json.dumps(enriched_card, indent=2), encoding="utf-8")
    (bundle_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (bundle_dir / "data_hash.txt").write_text(f"{data_hash}\n", encoding="utf-8")
    return bundle_dir


def load_versioned_artifact_dir(
    disease_key: str, version: str = "v2.5.0", root_dir: Path = PROJECT_ROOT
) -> Tuple[Any, Dict[str, Any], Dict[str, Any], str]:
    """Load model pipeline, card metadata, evaluation metrics, and data SHA-256 hash cleanly."""
    bundle_dir = root_dir / "models" / disease_key / version
    required = [bundle_dir / n for n in ("model.joblib", "card.json", "metrics.json", "data_hash.txt")]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Incomplete versioned model dir '{bundle_dir}': missing {missing}")

    pipe = joblib.load(required[0])
    card = json.loads(required[1].read_text(encoding="utf-8"))
    metrics = json.loads(required[2].read_text(encoding="utf-8"))
    data_hash = required[3].read_text(encoding="utf-8").strip()
    return pipe, card, metrics, data_hash


__all__ = [
    "DiseaseModule",
    "collect_library_versions",
    "compute_config_hash",
    "get_git_commit_short",
    "load_versioned_artifact_dir",
    "save_versioned_p5_bundle",
]
