"""Versioned model artifact & DiseaseModule directory bundler (`cdss.models.bundle`, §2.2, §4).

Purpose:
    Loads/verifies `models/<disease>/<version>/{model.joblib, card.json, metrics.json, data_hash.txt}`
    alongside `models/bundles/*_v2.5.0.joblib` (`DiseaseModule`).
Why:
    Matches both §2.2 `DiseaseModule` specification and §4 directory layout requirements.
"""

import json
from pathlib import Path
from typing import Any, Dict, Tuple

import joblib

from cdss.config import PROJECT_ROOT
from src.core.disease_module import DiseaseModule


def load_versioned_artifact_dir(
    disease_key: str, version: str = "v2.5.0", root_dir: Path = PROJECT_ROOT
) -> Tuple[Any, Dict[str, Any], Dict[str, Any], str]:
    """Load model pipeline, card metadata, evaluation metrics, and data SHA-256 hash from a versioned folder.

    Purpose:
        Reads §4 versioned artifact layout (`models/<disease>/<version>/`) cleanly into memory.
    Why:
        Provides reproducible traceability between raw SHA-256 data hash, model weights, and cards.

    Args:
        disease_key: Folder key (`"heart_failure"`, `"diabetes_early"`, `"ckd"`, `"ed_triage"`).
        version: Version tag (default `"v2.5.0"`).
        root_dir: Repository root directory.

    Returns:
        Tuple of `(fitted_pipeline, card_dict, metrics_dict, data_sha256)`.

    Raises:
        FileNotFoundError: If any required file in the bundle directory is missing.

    Example:
        >>> # pipe, card, metrics, h = load_versioned_artifact_dir("heart_failure")
        >>> pass
    """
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


__all__ = ["DiseaseModule", "load_versioned_artifact_dir"]
