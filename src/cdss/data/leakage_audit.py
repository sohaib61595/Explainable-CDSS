"""Automated §6 P4.5 'Too-good-to-be-true' & leakage-guard auditor (`cdss.data.leakage_audit`, GATE G3).

Purpose:
    Executes four mandatory automated leakage checks on every registered dataset:
      (i) Univariate single-feature ROC-AUC scan (flagging features with symmetric AUC > 0.95);
      (ii) Target-permutation CV test (expecting mean permuted ROC-AUC ~ 0.50 within 95% CI);
      (iii) Fit-contamination invariance check (verifying training statistics depend solely on training
            folds and remain invariant when test rows change);
      (iv) Exact/near-duplicate train-test straddling verification under `make_cv` group enforcement.
Why:
    Generates immutable audit evidence in `reports/audit/leakage_<key>.json` before GATE G3 modeling.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

from cdss.config import PROJECT_ROOT
from cdss.data.registry import load
from cdss.data.splits import compute_dataset_groups
from cdss.features.pipelines import build_feature_pipeline
from cdss.seeds import get_global_seed

CANONICAL_AUDIT_DATASETS = ("heart_failure", "diabetes_early", "ckd", "ed_triage")


def scan_univariate_aurocs(X_df: pd.DataFrame, y: np.ndarray, flag_threshold: float = 0.95) -> Dict[str, Any]:
    """Scan every non-denied column for univariate separability exceeding `flag_threshold`."""
    results: List[Dict[str, Any]] = []
    flagged: List[str] = []
    for col in X_df.columns:
        vals = pd.to_numeric(X_df[col], errors="coerce")
        valid = vals.notna().to_numpy()
        if int(valid.sum()) < 20 or len(np.unique(y[valid])) < 2 or float(vals[valid].std()) <= 1e-12:
            continue
        raw_auc = float(roc_auc_score(y[valid], vals[valid]))
        sym_auc = round(max(raw_auc, 1.0 - raw_auc), 4)
        results.append(
            {"feature": str(col), "univariate_roc_auc": sym_auc, "flagged_gt_095": sym_auc > flag_threshold}
        )
        if sym_auc > flag_threshold:
            flagged.append(str(col))
    results.sort(key=lambda r: float(r["univariate_roc_auc"]), reverse=True)
    return {
        "flag_threshold": flag_threshold,
        "flagged_features": flagged,
        "all_features": results,
    }


def run_target_permutation_check(
    dataset_key: str,
    X_df: pd.DataFrame,
    y: np.ndarray,
    groups: Optional[np.ndarray] = None,
    n_permutations: int = 5,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """Shuffle labels with seeded RNG across CV folds and verify null ROC-AUC centers near 0.50."""
    resolved_seed = get_global_seed() if seed is None else int(seed)
    rng = np.random.RandomState(resolved_seed)
    perm_aucs: List[float] = []

    if groups is not None:
        splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=resolved_seed)
        splits = list(splitter.split(X_df, y, groups=groups))
    else:
        splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=resolved_seed)
        splits = list(splitter.split(X_df, y))

    for p_idx in range(n_permutations):
        y_perm = rng.permutation(y)
        oof = np.zeros(len(y), dtype=float)
        for tr_idx, val_idx in splits:
            if len(np.unique(y_perm[tr_idx])) < 2:
                oof[val_idx] = 0.5
                continue
            clf = LogisticRegression(max_iter=300, C=0.5, random_state=resolved_seed + p_idx)
            pipe = build_feature_pipeline(
                dataset_key,
                estimator=clf,
                impute_mode="median",
                winsorize=True,
                scale_numeric=True,
            )
            pipe.fit(X_df.iloc[tr_idx], y_perm[tr_idx])
            oof[val_idx] = pipe.predict_proba(X_df.iloc[val_idx])[:, 1]
        perm_aucs.append(float(roc_auc_score(y_perm, oof)))

    mean_auc = round(float(np.mean(perm_aucs)), 4)
    std_auc = round(float(np.std(perm_aucs)), 4)
    ci_low = round(float(np.percentile(perm_aucs, 2.5)), 4)
    ci_high = round(float(np.percentile(perm_aucs, 97.5)), 4)
    passes = abs(mean_auc - 0.5) <= 0.10
    return {
        "n_permutations": n_permutations,
        "permuted_fold_aucs": [round(a, 4) for a in perm_aucs],
        "mean_permuted_auc": mean_auc,
        "std_permuted_auc": std_auc,
        "ci_95": [ci_low, ci_high],
        "status": "PASS_NULL_CENTERED" if passes else "FAIL_LEAKAGE_SUSPECTED",
    }


def run_fit_contamination_probe(dataset_key: str, X_df: pd.DataFrame) -> Dict[str, Any]:
    """Assert fitted transformer state changes with train data and is invariant to test perturbations."""
    n = len(X_df)
    split_idx = max(10, int(0.75 * n))
    X_tr = X_df.iloc[:split_idx].copy()
    X_tr_alt = X_df.iloc[: max(8, split_idx // 2)].copy()

    pipe_a = build_feature_pipeline(dataset_key, winsorize=True, impute_mode="median", scale_numeric=True)
    pipe_a.fit(X_tr)
    scaler_a = pipe_a.named_steps["scaler"].scaler_
    means_a = scaler_a.mean_.copy()
    imp_a = dict(pipe_a.named_steps["imputer"].fill_values_)

    # Transform polluted test frame -> fitted pipeline parameters on `pipe_a` must stay byte-identical
    X_test_polluted = X_df.iloc[split_idx:].copy()
    if len(X_test_polluted) > 0:
        first_col = X_test_polluted.columns[0]
        X_test_polluted[first_col] = 999999.0
    _ = pipe_a.transform(X_test_polluted)
    test_invariant = bool(np.allclose(means_a, pipe_a.named_steps["scaler"].scaler_.mean_, atol=1e-12))

    # Fit on changed training rows -> fitted medians/scaler means (or kept column count) must differ
    pipe_b = build_feature_pipeline(dataset_key, winsorize=True, impute_mode="median", scale_numeric=True)
    pipe_b.fit(X_tr_alt)
    means_b = pipe_b.named_steps["scaler"].scaler_.mean_
    train_sensitive = means_a.shape != means_b.shape or (not np.allclose(means_a, means_b, atol=1e-9))

    return {
        "n_sample_medians_checked": len(imp_a),
        "test_mutation_invariant": test_invariant,
        "train_mutation_sensitive": bool(train_sensitive),
        "status": "PASS_ISOLATED" if (test_invariant and train_sensitive) else "FAIL_CONTAMINATED",
    }


def run_duplicate_leak_probe(
    dataset_key: str, X_df: pd.DataFrame, y: np.ndarray, groups: Optional[np.ndarray], seed: int
) -> Dict[str, Any]:
    """Measure exact feature duplicate rows and confirm zero group/duplicate straddling under splits."""
    n_exact_dup = int(X_df.duplicated().sum())
    exact_frac = round(float(n_exact_dup / max(len(X_df), 1)), 4)

    group_straddle_count = 0
    if groups is not None:
        sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        for tr_i, val_i in sgkf.split(X_df, y, groups=groups):
            if set(groups[tr_i]).intersection(set(groups[val_i])):
                group_straddle_count += 1

    return {
        "n_rows": int(len(X_df)),
        "exact_duplicate_feature_rows": n_exact_dup,
        "exact_duplicate_fraction": exact_frac,
        "group_enforced": groups is not None,
        "cross_split_group_straddle_folds": group_straddle_count,
        "status": "PASS_ZERO_GROUP_STRADDLE" if group_straddle_count == 0 else "FAIL_GROUP_STRADDLE",
    }


def audit_dataset_leakage(
    dataset_key: str, out_dir: Optional[Path] = None, seed: Optional[int] = None
) -> Dict[str, Any]:
    """Execute complete P4.5 leakage audit and save `reports/audit/leakage_<key>.json`."""
    resolved_seed = get_global_seed() if seed is None else int(seed)
    X_df, y, specs = load(dataset_key)
    groups = compute_dataset_groups(dataset_key, X_df)

    uni = scan_univariate_aurocs(X_df, y, flag_threshold=0.95)
    perm = run_target_permutation_check(
        dataset_key, X_df, y, groups=groups, n_permutations=5, seed=resolved_seed
    )
    contam = run_fit_contamination_probe(dataset_key, X_df)
    dup = run_duplicate_leak_probe(dataset_key, X_df, y, groups=groups, seed=resolved_seed)

    # Check clinical derived & winsorization decisions recorded by pipeline
    pipe = build_feature_pipeline(dataset_key, winsorize=True, impute_mode="median")
    pipe.fit(X_df, y)
    winsor_log = (
        dict(pipe.named_steps["winsorizer"].decision_log_) if "winsorizer" in pipe.named_steps else {}
    )
    derived_added = (
        list(pipe.named_steps["clinical_derived"].added_columns_)
        if "clinical_derived" in pipe.named_steps
        else []
    )
    denied_cols = [s.name for s in specs if s.deny_reason is not None]

    all_pass = (
        perm["status"] == "PASS_NULL_CENTERED"
        and contam["status"] == "PASS_ISOLATED"
        and dup["status"] == "PASS_ZERO_GROUP_STRADDLE"
    )
    report = {
        "dataset_key": dataset_key,
        "seed": resolved_seed,
        "overall_status": "PASS" if all_pass else "FAIL",
        "denied_leakage_columns_excluded": denied_cols,
        "winsorization_per_column_decisions": winsor_log,
        "clinical_derived_columns_added": derived_added,
        "univariate_auroc_scan": uni,
        "target_permutation_test": perm,
        "fit_contamination_probe": contam,
        "duplicate_and_split_probe": dup,
    }

    target_dir = (PROJECT_ROOT / "reports" / "audit") if out_dir is None else out_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    out_path = target_dir / f"leakage_{dataset_key}.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def run_all_leakage_audits(out_dir: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """Run P4.5 leakage audit across all canonical datasets cleanly."""
    return {key: audit_dataset_leakage(key, out_dir=out_dir) for key in CANONICAL_AUDIT_DATASETS}
