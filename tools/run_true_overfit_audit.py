"""True Out-of-Fold Overfitting / Underfitting & Medical Metrics Audit (Zero In-Sample Fallback).

Purpose:
    Reconstructs each P5 1-SE winning model AND each UI runtime family directly from
    `reports/metrics/<ds>_<model>_run.json` (`best_params`) inside leak-free 5-fold
    Stratified/Group CV, measuring exact Train vs. CV gaps, Shuffled-Label AUC,
    and full clinical metrics (Sens, Spec, PPV, NPV, F2, LR+, LR-, Youden J, BSS,
    ECE equal-frequency & equal-width, Calibration Slope/Intercept, DCA Net Benefit).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys
from typing import Any, Dict, List

import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

from cdss.data.registry import load
from cdss.data.splits import compute_dataset_groups
from cdss.eval.metrics import compute_comprehensive_predictive_metrics
from cdss.features.pipelines import build_feature_pipeline
from cdss.models.tuning import build_estimator_with_params
from src.models.calibration_and_dca import compute_decision_curve

OUT_JSON = ROOT / "reports" / "qa" / "TRUE_OVERFIT_AUDIT.json"


def _audit_one(ds_key: str, model_key: str) -> Dict[str, Any]:
    run_file = ROOT / "reports" / "metrics" / f"{ds_key}_{model_key}_run.json"
    run_data = json.loads(run_file.read_text(encoding="utf-8"))
    best_params = run_data.get("tuning", {}).get("best_params", {})
    X_df, y_arr, specs = load(ds_key)
    y = np.asarray(y_arr, dtype=int)
    feat_cols = [s.name for s in specs if not s.deny_reason and s.name in X_df.columns]
    X = X_df[feat_cols].copy()

    groups = compute_dataset_groups(ds_key, X_df)
    if groups is not None and len(np.unique(groups)) >= 5:
        splits = list(StratifiedGroupKFold(n_splits=5).split(X, y, groups))
        cv_name = "5-fold StratifiedGroupKFold"
    else:
        splits = list(StratifiedKFold(n_splits=5, shuffle=True, random_state=42).split(X, y))
        cv_name = "5-fold StratifiedKFold (seed=42)"

    scale = model_key in {"lr_l1", "mlp"}
    oof_p = np.zeros(len(y), dtype=float)
    tr_aucs: List[float] = []
    cv_aucs: List[float] = []
    tr_lls: List[float] = []
    cv_lls: List[float] = []
    tr_briers: List[float] = []

    for tr_idx, te_idx in splits:
        est = build_estimator_with_params(model_key, best_params, seed=42)
        if model_key == "ebm" and len(tr_idx) > 1000:
            est.set_params(interactions=0)
        pipe = build_feature_pipeline(
            ds_key, estimator=est, winsorize=True, impute_mode="median", scale_numeric=scale
        )
        pipe.fit(X.iloc[tr_idx].copy(), y[tr_idx])
        p_tr = np.clip(pipe.predict_proba(X.iloc[tr_idx].copy())[:, 1], 1e-6, 1.0 - 1e-6)
        p_te = np.clip(pipe.predict_proba(X.iloc[te_idx].copy())[:, 1], 1e-6, 1.0 - 1e-6)
        oof_p[te_idx] = p_te
        tr_aucs.append(float(roc_auc_score(y[tr_idx], p_tr)))
        cv_aucs.append(float(roc_auc_score(y[te_idx], p_te)))
        tr_lls.append(float(log_loss(y[tr_idx], p_tr)))
        cv_lls.append(float(log_loss(y[te_idx], p_te)))
        tr_briers.append(float(brier_score_loss(y[tr_idx], p_tr)))

    # Shuffled-label leakage test
    rng = np.random.default_rng(42)
    y_shuf = rng.permutation(y)
    shuf_p = np.zeros(len(y), dtype=float)
    for tr_idx, te_idx in splits:
        est_s = build_estimator_with_params(model_key, best_params, seed=42)
        pipe_s = build_feature_pipeline(
            ds_key, estimator=est_s, winsorize=True, impute_mode="median", scale_numeric=scale
        )
        pipe_s.fit(X.iloc[tr_idx].copy(), y_shuf[tr_idx])
        shuf_p[te_idx] = np.clip(pipe_s.predict_proba(X.iloc[te_idx].copy())[:, 1], 1e-6, 1.0 - 1e-6)
    shuf_auc = float(roc_auc_score(y_shuf, shuf_p))

    tr_auc_m = float(np.mean(tr_aucs))
    cv_auc_m = float(np.mean(cv_aucs))
    tr_ll_m = float(np.mean(tr_lls))
    cv_ll_m = float(np.mean(cv_lls))
    cv_brier = float(brier_score_loss(y, oof_p))
    auc_gap = tr_auc_m - cv_auc_m
    ll_ratio = cv_ll_m / max(tr_ll_m, 1e-6)

    met = compute_comprehensive_predictive_metrics(y, oof_p, threshold=0.5, ece_bins=10)
    op = met["operating_point"]
    sens, spec = float(op["sensitivity"]), float(op["specificity"])
    prev = float(met["prevalence"])
    brier_ref = prev * (1.0 - prev)
    bss = (1.0 - cv_brier / brier_ref) if brier_ref > 0 else 0.0
    lr_plus = (sens / (1.0 - spec)) if spec < 1.0 else (math.inf if sens > 0 else 0.0)
    lr_minus = ((1.0 - sens) / spec) if spec > 0 else math.inf
    dca = compute_decision_curve(y, oof_p, thresholds=[0.10, 0.20, 0.30, 0.50])
    nb_20 = next((x["net_benefit_model"] for x in dca["curve"] if abs(x["threshold"] - 0.20) < 1e-6), None)
    all_20 = next(
        (x["net_benefit_treat_all"] for x in dca["curve"] if abs(x["threshold"] - 0.20) < 1e-6), None
    )

    verdict = "WELL_FITTED"
    if tr_auc_m < 0.72 and cv_auc_m < 0.70:
        verdict = "UNDERFITTED"
    elif auc_gap > 0.08 or (ll_ratio > 1.8 and cv_ll_m > 0.05):
        verdict = "OVERFITTED_OR_HIGH_VARIANCE"
    elif auc_gap > 0.04 or (ll_ratio > 1.35 and cv_ll_m > 0.05):
        verdict = "MILD_OVERFIT_GAP"

    return {
        "dataset": ds_key,
        "model": model_key,
        "best_params": best_params,
        "cv_scheme": cv_name,
        "n_rows": int(len(y)),
        "n_features": int(len(feat_cols)),
        "prevalence": round(prev, 4),
        "train_auc": round(tr_auc_m, 4),
        "cv_auc": round(cv_auc_m, 4),
        "cv_auc_std": round(float(np.std(cv_aucs)), 4),
        "auc_gap": round(auc_gap, 4),
        "train_log_loss": round(tr_ll_m, 4),
        "cv_log_loss": round(cv_ll_m, 4),
        "ll_cv_train_ratio": round(ll_ratio, 3),
        "train_brier": round(float(np.mean(tr_briers)), 4),
        "cv_brier": round(cv_brier, 4),
        "brier_skill_score": round(bss, 4),
        "cv_auprc": round(float(average_precision_score(y, oof_p)), 4),
        "ece_equal_frequency": met["ece_equal_frequency"],
        "ece_equal_width": met["ece_equal_width"],
        "calibration_slope": met["calibration_slope"],
        "calibration_intercept": met["calibration_intercept"],
        "sensitivity_at_0_5": round(sens, 4),
        "specificity_at_0_5": round(spec, 4),
        "ppv_at_0_5": op["ppv"],
        "npv_at_0_5": op["npv"],
        "f2_at_0_5": op["f2_score"],
        "youden_j": round(sens + spec - 1.0, 4),
        "lr_plus": "inf" if math.isinf(lr_plus) else round(lr_plus, 3),
        "lr_minus": "inf" if math.isinf(lr_minus) else round(lr_minus, 3),
        "dca_nb_at_0_20": nb_20,
        "dca_treat_all_at_0_20": all_20,
        "shuffled_label_auc": round(shuf_auc, 4),
        "fit_verdict": verdict,
    }


def main() -> None:
    p5_sel = json.loads(
        (ROOT / "reports" / "metrics" / "p5_model_selection.json").read_text(encoding="utf-8")
    )
    results: List[Dict[str, Any]] = []
    # Audit BOTH each 1-SE P5 winner AND logistic/lgbm baseline reference on each dataset
    for ds_key in ("heart_failure", "diabetes_early", "ckd", "ed_triage"):
        winner = str(p5_sel[ds_key]["selection"]["selected_model_key"])
        to_check = list(dict.fromkeys([winner, "lgbm", "lr_l1"]))
        for mk in to_check:
            row = _audit_one(ds_key, mk)
            row["is_1se_winner"] = mk == winner
            results.append(row)
            print(
                f"{ds_key:15s} | {mk:8s} {'*' if mk==winner else ' '} | "
                f"trAUC={row['train_auc']:.4f} cvAUC={row['cv_auc']:.4f} gap={row['auc_gap']:+.4f} | "
                f"trLL={row['train_log_loss']:.4f} cvLL={row['cv_log_loss']:.4f} (x{row['ll_cv_train_ratio']:.2f}) | "
                f"shuf={row['shuffled_label_auc']:.4f} | BSS={row['brier_skill_score']:.3f} | "
                f"ECE_ef={row['ece_equal_frequency']:.4f} slope={row['calibration_slope']:.3f} | {row['fit_verdict']}"
            )
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved {len(results)} true OOF audit rows to {OUT_JSON}")


if __name__ == "__main__":
    main()
