"""Statistical model comparison (Nadeau-Bengio corrected t-test) & learning curves (`cdss.eval.comparison`, P6).

Purpose:
    1. Nadeau & Bengio (2003, Machine Learning 52:239-281) corrected resampled paired t-test correcting
       for fold overlap across repeated CV runs:
         t = mean(d) / sqrt((1/J + n_test/n_train) * s^2_d), df = J - 1.
    2. Learning curve generation across sample size fractions `[0.3, 0.5, 0.7, 0.85, 1.0]` inside CV.
Why:
    Naive independent paired t-tests over CV folds severely inflate Type-I false positives due to shared
    training observations; learning curves reveal whether sample size or signal limits performance.
"""

from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np
from scipy.stats import t as t_dist
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

from cdss.data.registry import load
from cdss.data.splits import compute_dataset_groups
from cdss.seeds import get_global_seed


def nadeau_bengio_corrected_ttest(metric_diffs: Sequence[float], n_train: int, n_test: int) -> Dict[str, Any]:
    """Compute corrected resampled paired t-statistic & two-sided p-value (Nadeau & Bengio 2003).

    Args:
        metric_diffs: Per-fold differences `score_A_j - score_B_j` across `J` CV splits.
        n_train: Training set size per fold.
        n_test: Test/validation set size per fold.
    """
    diffs = np.asarray(metric_diffs, dtype=float)
    j = len(diffs)
    if j < 2:
        raise ValueError("Need at least 2 CV folds to compute Nadeau-Bengio variance.")
    if n_train <= 0 or n_test <= 0:
        raise ValueError("n_train and n_test must be strictly positive.")

    mean_diff = float(np.mean(diffs))
    var_diff = float(np.var(diffs, ddof=1))
    corr_factor = (1.0 / j) + (float(n_test) / float(n_train))
    corrected_se = float(np.sqrt(max(corr_factor * var_diff, 0.0)))

    if corrected_se <= 1e-12:
        t_stat = 0.0 if abs(mean_diff) <= 1e-12 else float(np.sign(mean_diff) * 1e6)
        p_val = 1.0 if abs(mean_diff) <= 1e-12 else 0.0
    else:
        t_stat = float(mean_diff / corrected_se)
        p_val = float(2.0 * t_dist.sf(abs(t_stat), df=j - 1))

    return {
        "n_folds": int(j),
        "n_train": int(n_train),
        "n_test": int(n_test),
        "mean_diff": round(mean_diff, 6),
        "corrected_se": round(corrected_se, 6),
        "t_statistic": round(t_stat, 4),
        "df": int(j - 1),
        "p_value": round(p_val, 6),
        "significant_alpha_005": bool(p_val < 0.05),
    }


def compute_learning_curve_data(
    dataset_key: str,
    pipeline_factory: Callable[[], Any],
    fractions: Sequence[float] = (0.30, 0.50, 0.70, 0.85, 1.0),
    n_splits: int = 5,
    seed: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Compute outer-CV learning curve (`train_size` fraction vs ROC-AUC & log-loss) cleanly."""
    resolved_seed = get_global_seed() if seed is None else int(seed)
    X_df, y, _ = load(dataset_key)
    groups = compute_dataset_groups(dataset_key, X_df)

    if groups is not None:
        splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=resolved_seed)
        folds = list(splitter.split(X_df, y, groups=groups))
    else:
        splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=resolved_seed)
        folds = list(splitter.split(X_df, y))

    rng = np.random.RandomState(resolved_seed)
    rows: List[Dict[str, Any]] = []
    for frac in fractions:
        fold_aucs: List[float] = []
        fold_losses: List[float] = []
        train_sizes: List[int] = []
        for tr_i, val_i in folds:
            if len(np.unique(y[val_i])) < 2:
                continue
            if frac < 1.0:
                # Stratified subsample inside training fold only
                pos_idx = tr_i[y[tr_i] == 1]
                neg_idx = tr_i[y[tr_i] == 0]
                n_pos = max(4, int(round(len(pos_idx) * frac)))
                n_neg = max(4, int(round(len(neg_idx) * frac)))
                chosen_pos = rng.choice(pos_idx, size=min(n_pos, len(pos_idx)), replace=False)
                chosen_neg = rng.choice(neg_idx, size=min(n_neg, len(neg_idx)), replace=False)
                sub_tr = np.concatenate([chosen_pos, chosen_neg])
            else:
                sub_tr = tr_i

            if len(np.unique(y[sub_tr])) < 2:
                continue
            train_sizes.append(len(sub_tr))
            pipe = pipeline_factory()
            pipe.fit(X_df.iloc[sub_tr], y[sub_tr])
            probs = np.clip(pipe.predict_proba(X_df.iloc[val_i])[:, 1], 1e-6, 1.0 - 1e-6)
            fold_aucs.append(float(roc_auc_score(y[val_i], probs)))
            fold_losses.append(float(log_loss(y[val_i], probs)))

        rows.append(
            {
                "dataset_key": dataset_key,
                "train_fraction": float(frac),
                "mean_train_samples": int(round(float(np.mean(train_sizes)))) if train_sizes else 0,
                "mean_val_roc_auc": round(float(np.mean(fold_aucs)), 4) if fold_aucs else None,
                "std_val_roc_auc": round(float(np.std(fold_aucs)), 4) if fold_aucs else None,
                "mean_val_log_loss": round(float(np.mean(fold_losses)), 4) if fold_losses else None,
            }
        )
    return rows


__all__ = ["compute_learning_curve_data", "nadeau_bengio_corrected_ttest"]
