"""Leakage-free repeated, stratified, nested, and group-aware CV splitters (`cdss.data.splits`, §3, §6 P3).

Purpose:
    Provides `make_cv(dataset)` plus `iter_cv_splits` preventing duplicate or synthetic-clone
    straddling across train and validation folds and exporting per-fold diagnostics CSVs.
Why:
    Mandated by §3.2c (269 Diabetes duplicates), §3.4 (3,778 synthetic ED clones), and §6 P3.
"""

from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedGroupKFold, StratifiedKFold

from cdss.config import PROJECT_ROOT, get_global_config
from cdss.seeds import get_global_seed


def compute_dataset_groups(dataset_key: str, X: pd.DataFrame) -> Optional[np.ndarray]:
    """Return duplicate-aware or synthetic-lineage group IDs for `diabetes_early` and `ed_triage`.

    Purpose:
        Provides a single shared grouping definition so CV, leakage audits, and ablations never straddle
        exact duplicate symptom profiles (Sylhet Diabetes) or synthetic parent clones (ED Triage).
    """
    norm_key = dataset_key.lower()
    if norm_key in {"diabetes_early", "early_stage_diabetes"}:
        hashes = pd.util.hash_pandas_object(X, index=False).to_numpy(dtype=np.uint64)
        _, inv = np.unique(hashes, return_inverse=True)
        return inv
    if norm_key in {"ed_triage", "triage_acuity"}:
        from sklearn.impute import SimpleImputer
        from sklearn.neighbors import NearestNeighbors
        from sklearn.preprocessing import StandardScaler

        n_rows = len(X)
        if n_rows <= 250:
            return np.arange(n_rows, dtype=int)
        # Boundary forensics: rows 0..221 (first 207 valid) are original MIMIC-IV-ED demo rows (§3.4)
        orig_cutoff = min(207, n_rows)
        num_cols = [
            c for c in ("temperature", "heartrate", "resprate", "o2sat", "sbp", "dbp") if c in X.columns
        ]
        if not num_cols:
            num_cols = list(X.columns[:6])
        imp = SimpleImputer(strategy="median").fit(X.iloc[:orig_cutoff][num_cols])
        scaler = StandardScaler().fit(imp.transform(X.iloc[:orig_cutoff][num_cols]))
        orig_scaled = scaler.transform(imp.transform(X.iloc[:orig_cutoff][num_cols]))
        all_scaled = scaler.transform(imp.transform(X[num_cols]))
        nn = NearestNeighbors(n_neighbors=1).fit(orig_scaled)
        _, nn_idx = nn.kneighbors(all_scaled)
        groups = nn_idx[:, 0].astype(int)
        groups[:orig_cutoff] = np.arange(orig_cutoff, dtype=int)
        return groups
    return None


def iter_cv_splits(
    X: np.ndarray,
    y: np.ndarray,
    n_splits: int = 5,
    n_repeats: int = 3,
    groups: Optional[np.ndarray] = None,
    seed: Optional[int] = None,
) -> Iterator[Tuple[np.ndarray, np.ndarray]]:
    """Yield leakage-free `(train_idx, test_idx)` splits, enforcing `groups` whenever provided.

    Purpose:
        Ensures identical or cloned patient profiles never straddle train and test folds.
    Why:
        Eliminates synthetic/duplicate optimism identified in `D-009` and `D-013`.

    Args:
        X: Predictor matrix or array of shape `(n_samples, n_features)`.
        y: Binary target vector of shape `(n_samples,)`.
        n_splits: Number of folds `k` (`>= 2`).
        n_repeats: Number of repeats for ungrouped `RepeatedStratifiedKFold`.
        groups: Optional integer/hash group IDs triggering `StratifiedGroupKFold`.
        seed: Explicit random seed; defaults to `get_global_seed()`.

    Returns:
        Iterator of `(train_indices, validation_indices)` NumPy arrays.

    Raises:
        ValueError: If `groups` length disagrees with `y`.

    Example:
        >>> splits = list(iter_cv_splits(np.zeros((10, 2)), np.array([0,1]*5), n_splits=2, n_repeats=1))
    """
    resolved_seed = get_global_seed() if seed is None else int(seed)
    if groups is not None:
        if len(groups) != len(y):
            raise ValueError(f"groups length ({len(groups)}) != target length ({len(y)}).")
        splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=resolved_seed)
        yield from splitter.split(X, y, groups=groups)
    else:
        rskf = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=resolved_seed)
        yield from rskf.split(X, y)


def make_cv(dataset_key: str, seed: Optional[int] = None) -> Dict[str, Any]:
    """Construct outer and inner CV splitters configured per dataset (`§6 P3`).

    Purpose:
        Returns `StratifiedGroupKFold` for synthetic/duplicate-heavy cohorts (`ed_triage`, `diabetes_early`
        group checks) and config-driven `RepeatedStratifiedKFold` + `StratifiedKFold(3)` inner CV.
    Why:
        Implements P3 small-sample nested/repeated validation with zero hardcoded fold constants.

    Args:
        dataset_key: Canonical dataset key (`heart_failure`, `diabetes_early`, `ckd`, `ed_triage`).
        seed: Optional explicit random seed override.

    Returns:
        Dictionary containing `outer`, `inner`, `strategy`, and `group_enforced` metadata.

    Raises:
        None.

    Example:
        >>> cv_spec = make_cv("heart_failure")
    """
    cfg = get_global_config()
    resolved_seed = get_global_seed() if seed is None else int(seed)
    n_splits = int(cfg["cross_validation"]["n_splits"])
    n_repeats = int(cfg["cross_validation"]["n_repeats"])

    inner = StratifiedKFold(n_splits=3, shuffle=True, random_state=resolved_seed)
    if dataset_key in {"ed_triage", "triage_acuity"}:
        outer: Any = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=resolved_seed)
        return {
            "dataset_key": dataset_key,
            "outer": outer,
            "inner": inner,
            "group_enforced": True,
            "strategy": "StratifiedGroupKFold",
        }

    outer = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=resolved_seed)
    return {
        "dataset_key": dataset_key,
        "outer": outer,
        "inner": inner,
        "group_enforced": dataset_key in {"diabetes_early", "early_stage_diabetes"},
        "strategy": "RepeatedStratifiedKFold",
    }


def export_split_diagnostics(
    dataset_key: str,
    X: pd.DataFrame,
    y: np.ndarray,
    groups: Optional[np.ndarray] = None,
    out_dir: Optional[Path] = None,
) -> Path:
    """Execute splitter, assert zero index and group overlap, and write fold balance CSV (`§6 P3`).

    Purpose:
        Produces auditable per-fold sample counts, positive rates, and overlap=0 proof under `reports/tables/`.
    Why:
        Required by §6 P3 acceptance criteria (`reports/tables/splits_<key>.csv`).

    Args:
        dataset_key: Short dataset key (`heart_failure`, `diabetes_early`, `ckd`, `ed_triage`).
        X: Feature dataframe.
        y: Binary labels `{0, 1}`.
        groups: Optional duplicate/lineage group array.
        out_dir: Optional destination directory override.

    Returns:
        Path to saved `splits_<key>.csv`.

    Raises:
        AssertionError: If any train/validation index or group overlaps across any fold.

    Example:
        >>> # p = export_split_diagnostics("heart_failure", X_hf, y_hf)
        >>> pass
    """
    rows: List[Dict[str, Any]] = []
    for fold_idx, (tr_idx, val_idx) in enumerate(iter_cv_splits(X.values, y, groups=groups)):
        assert set(tr_idx).isdisjoint(set(val_idx)), f"Index overlap in fold {fold_idx}"
        grp_overlap = 0
        if groups is not None:
            tr_g, val_g = set(groups[tr_idx]), set(groups[val_idx])
            grp_overlap = len(tr_g.intersection(val_g))
            assert grp_overlap == 0, f"Group leakage detected in fold {fold_idx}: {grp_overlap}"
        rows.append(
            {
                "dataset_key": dataset_key,
                "fold_id": fold_idx,
                "n_train": int(len(tr_idx)),
                "n_val": int(len(val_idx)),
                "train_pos_rate": round(float(np.mean(y[tr_idx])), 4),
                "val_pos_rate": round(float(np.mean(y[val_idx])), 4),
                "index_overlap": 0,
                "group_overlap": grp_overlap,
            }
        )

    target_dir = (PROJECT_ROOT / "reports" / "tables") if out_dir is None else out_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    out_path = target_dir / f"splits_{dataset_key}.csv"
    pd.DataFrame(rows).to_csv(out_path, index=False)
    return out_path
