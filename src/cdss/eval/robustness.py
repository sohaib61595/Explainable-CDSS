"""Phase P10 comprehensive robustness, missingness, unit-error, prior-shift & spread suite (`cdss.eval.robustness`).

Purpose:
    Implements all Phase P10 robustness evaluations:
      1) MCAR missingness stress curves (`0%–50%`) + clinically realistic labs-missing pattern
         paired with Compliance Gate fallback behavior (Nazar 2026);
      2) Cross-disease Gaussian/physiologic perturbation noise summary (Schwarz 2025 / P7.9);
      3) Unit-error injection tests (`mg/dL <-> umol/L`, `F <-> C`) against Compliance Gate;
      4) Diabetes (`diabetes_early`) prior-shift calibration-in-the-large evaluation (`5%`, `10%`, `25%`);
      5) Multi-seed & cross-model-family spread (`lr_l1`, `rf`, `ebm`, `lgbm`, `xgb`, `catboost`);
      6) Structured Limitations Register (`reports/tables/robustness_limitations.csv`).
Why:
    Satisfies §6 P10 acceptance with reproducible tables (`robustness_*.csv`) and plots (`p10_*.png`).
"""

import csv
import glob
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

from cdss.config import PROJECT_ROOT
from cdss.data.schema import detect_unit_suspicion
from cdss.eval.calibration_eval import expected_calibration_error
from cdss.seeds import get_global_seed
from ml_pipeline.cdss_engine import adjust_probability_prior_shift
from src.audit.robustness_and_bias import run_gaussian_noise_audit
from src.audit.stress_tests import run_missingness_stress_test
from src.data.missingness import check_data_compliance
from src.data.preprocessing import (
    get_ckd_data_and_pipeline,
    get_diabetes_data_and_pipeline,
    get_heart_failure_data_and_pipeline,
    get_triage_data_and_pipeline,
)

# Vital/symptom columns preserved when "labs_missing_vitals_present" clinical pattern is simulated
CLINICAL_BEDSIDE_KEEP: Dict[str, set[str]] = {
    "heart_failure": {"age", "sex", "anaemia", "diabetes", "high_blood_pressure", "smoking"},
    "diabetes_early": {
        "age",
        "gender",
        "polyuria",
        "polydipsia",
        "sudden_weight_loss",
        "weakness",
        "polyphagia",
        "genital_thrush",
        "visual_blurring",
        "itching",
        "irritability",
        "delayed_healing",
        "partial_paresis",
        "muscle_stiffness",
        "alopecia",
        "obesity",
    },
    "ckd": {"age", "bp", "htn", "dm", "cad", "appet", "pe", "ane"},
    "ed_triage": {"temperature", "heartrate", "resprate", "o2sat", "sbp", "dbp", "pain_score"},
}

LIMITATIONS_RECORDS: List[Dict[str, str]] = [
    {
        "cohort_or_scope": "heart_failure",
        "limitation_category": "Single-Centre Sample Size",
        "evidence_detail": "299 patients (96 mortality events) from Faisalabad Institute of Cardiology only (2015); age < 45 subgroup has n=18 (INSUFFICIENT_EVIDENCE).",
        "operational_mitigation": "Nested 5x10 CV, Platt sigmoid calibration, shallow/regularized ensembles, and exclusion of follow-up leakage column 'time'.",
    },
    {
        "cohort_or_scope": "diabetes_early",
        "limitation_category": "Hospital-Sample Prevalence & Duplicate Bias",
        "evidence_detail": "61.54% positive rate from Sylhet Diabetes Hospital questionnaire cohort plus 269/520 exact duplicate feature profiles.",
        "operational_mitigation": "StratifiedGroupKFold on SHA-256 profile hashes (0.9925 -> 0.9528 AUC) plus exposed community prior-shift logit slider.",
    },
    {
        "cohort_or_scope": "diabetes_early & ckd",
        "limitation_category": "Regional Non-Pakistani Origin",
        "evidence_detail": "Early Diabetes originates from Sylhet, Bangladesh; CKD originates from Apollo Hospitals, Tamil Nadu, India.",
        "operational_mitigation": "Explicit UI and documentation caveat restricting 'locally collected Pakistani data' claims strictly to Heart Failure.",
    },
    {
        "cohort_or_scope": "ckd",
        "limitation_category": "Expert-Label Clinical Circularity & Missing Sex",
        "evidence_detail": "Serum creatinine, albuminuria, specific gravity, and hemoglobin yield near-trivial ROC-AUC (~1.0); biological sex is absent.",
        "operational_mitigation": "P4.5 Too-Good-to-Be-True audit, 'no direct renal markers' ablation, and strict refusal to fabricate CKD-EPI eGFR during CKD training.",
    },
    {
        "cohort_or_scope": "ed_triage [SYNTHETIC]",
        "limitation_category": "Synthetic Augmentation & Missing edstays",
        "evidence_detail": "4,000 rows expanded from ~222 MIMIC-IV-ED demo stays; odd respiratory rates rise 7.54% -> 47.73%; edstays.csv disposition absent.",
        "operational_mitigation": "Mandatory source_row_id StratifiedGroupKFold (0.7607 vs 0.9254 AUC), real-only sanity check (n=207, 0.6621), blocked ED-A, and [SYNTHETIC] tagging everywhere.",
    },
    {
        "cohort_or_scope": "All Modules",
        "limitation_category": "No External Multi-Site Validation",
        "evidence_detail": "No multi-centre external test dataset across independent Pakistani primary-care or BHU laboratories has been evaluated yet.",
        "operational_mitigation": "Tracked as TODO-VERIFY in 10_open_questions.md; Research Prototype ONLY banner enforced across UI, cards, and FHIR exports.",
    },
    {
        "cohort_or_scope": "Clinical Workflow",
        "limitation_category": "No Prospective Clinical Evaluation",
        "evidence_detail": "Offline retrospective CV metrics and synthetic latency benchmarks do not prove bedside patient outcomes or clinician trust calibration.",
        "operational_mitigation": "Prospective usability study & HAAZIQ/BHU prospective validation formally queued in Future Work & FIXAIH Pillar 6 (PROSPECTIVE_PENDING).",
    },
]


def _write_csv(path: Path, rows: List[Dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if rows:
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    return path


def _make_builder_and_clf(ds_key: str, seed: int) -> Tuple[Any, Any, str, Path]:
    from lightgbm import LGBMClassifier
    from sklearn.ensemble import RandomForestClassifier
    from xgboost import XGBClassifier

    d_dir = PROJECT_ROOT / "datasets"
    if ds_key == "heart_failure":
        clf = RandomForestClassifier(n_estimators=120, max_depth=4, random_state=seed)
        return (
            get_heart_failure_data_and_pipeline,
            clf,
            "pakistan_heart_failure.csv",
            d_dir / "pakistan_heart_failure.csv",
        )
    if ds_key == "diabetes_early":
        clf = XGBClassifier(
            n_estimators=80, max_depth=3, learning_rate=0.08, eval_metric="logloss", random_state=seed
        )
        return (
            get_diabetes_data_and_pipeline,
            clf,
            "early_stage_diabetes.csv",
            d_dir / "early_stage_diabetes.csv",
        )
    if ds_key == "ckd":
        clf = LGBMClassifier(n_estimators=80, max_depth=3, learning_rate=0.08, verbose=-1, random_state=seed)
        return (
            get_ckd_data_and_pipeline,
            clf,
            "chronic_kidney_disease.csv",
            d_dir / "chronic_kidney_disease.csv",
        )
    clf = LGBMClassifier(n_estimators=80, max_depth=4, learning_rate=0.08, verbose=-1, random_state=seed)
    return get_triage_data_and_pipeline, clf, "triage.csv", d_dir / "triage.csv"


def _apply_mask_to_pipeline(
    pipe: Any, X_va: Any, ds_key: str, rate: float, labs_only: bool, rng: np.random.RandomState
) -> np.ndarray:
    """Transform pre-imputer raw data, inject MCAR or labs-missing mask, and score downstream."""
    # Pre-imputer step index: 0 for HF (no cleaner), 1 for cleaner/encoder/extractor pipelines
    if "cleaner" in pipe.named_steps:
        arr = pipe.named_steps["cleaner"].transform(X_va)
        downstream = pipe[1:]
        col_names = list(getattr(X_va, "columns", []))
    elif "encoder" in pipe.named_steps:
        arr = pipe.named_steps["encoder"].transform(X_va)
        downstream = pipe[1:]
        col_names = list(getattr(X_va, "columns", []))
    elif "extractor" in pipe.named_steps:
        arr = pipe.named_steps["extractor"].transform(X_va)
        downstream = pipe[1:]
        col_names = ["temperature", "heartrate", "resprate", "o2sat", "sbp", "dbp", "pain_score"] + [
            f"cc_{i}" for i in range(max(0, arr.shape[1] - 7))
        ]
    else:
        arr = X_va.values.astype(float).copy()
        downstream = pipe
        col_names = list(getattr(X_va, "columns", []))

    arr_masked = arr.astype(float).copy()
    if labs_only:
        keep_set = CLINICAL_BEDSIDE_KEEP.get(ds_key, set())
        for j, cname in enumerate(col_names[: arr_masked.shape[1]]):
            if str(cname).lower() not in keep_set:
                arr_masked[:, j] = np.nan
    elif rate > 0.0:
        mask = rng.rand(*arr_masked.shape) < rate
        arr_masked[mask] = np.nan

    return np.asarray(downstream.predict_proba(arr_masked)[:, 1], dtype=float)


def _compliance_block_rate_for_mask(
    rate: float, labs_only: bool, n_trials: int = 80, seed: int = 42
) -> float:
    """Measure % of synthetic patient intakes suppressed by `check_data_compliance` under identical mask."""
    base_patient = {
        "age": 58.0,
        "sys": 135.0,
        "dia": 84.0,
        "hr": 82.0,
        "spo2": 97.0,
        "creatinine": 1.4,
        "hba1c": 7.1,
        "fbg": 138.0,
        "lvef": 44.0,
    }
    lab_keys = {"creatinine", "hba1c", "fbg", "lvef"}
    core_keys = list(base_patient.keys())
    rng = np.random.RandomState(seed)
    blocked = 0
    for _ in range(n_trials):
        rec = dict(base_patient)
        if labs_only:
            for lk in lab_keys:
                rec[lk] = None  # type: ignore[assignment]
        elif rate > 0.0:
            for ck in core_keys:
                if rng.rand() < rate:
                    rec[ck] = None  # type: ignore[assignment]
        if not check_data_compliance(rec)["compliant"]:
            blocked += 1
    return round(100.0 * blocked / float(n_trials), 2)


def evaluate_p10_missingness_and_labs_stress(
    out_tables_dir: Optional[Path] = None,
    out_figures_dir: Optional[Path] = None,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Run P10 0–50% MCAR & labs-missing stress test with Compliance Gate concordance plot."""
    t_dir = (PROJECT_ROOT / "reports" / "tables") if out_tables_dir is None else out_tables_dir
    f_dir = (PROJECT_ROOT / "reports" / "figures") if out_figures_dir is None else out_figures_dir
    t_dir.mkdir(parents=True, exist_ok=True)
    f_dir.mkdir(parents=True, exist_ok=True)

    rows: List[Dict[str, Any]] = []
    scenarios: List[Tuple[str, float, bool]] = [
        ("MCAR 0%", 0.0, False),
        ("MCAR 10%", 0.10, False),
        ("MCAR 20%", 0.20, False),
        ("MCAR 30%", 0.30, False),
        ("MCAR 40%", 0.40, False),
        ("MCAR 50%", 0.50, False),
        ("Labs Missing / Vitals Present", 0.0, True),
    ]

    rng = np.random.RandomState(seed)
    for ds_key in ("heart_failure", "diabetes_early", "ckd", "ed_triage"):
        loader_fn, clf_tmpl, _, csv_path = _make_builder_and_clf(ds_key, seed)
        X_df, y_obj, _, _ = loader_fn(str(csv_path), clf_tmpl)
        y_arr = np.asarray(y_obj, dtype=int)
        splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)

        for label, rate, labs_only in scenarios:
            oof = np.zeros(len(y_arr), dtype=float)
            for fold_idx, (tr_i, va_i) in enumerate(splitter.split(X_df, y_arr)):
                clf_cls = type(clf_tmpl)
                kwargs = clf_tmpl.get_params()
                kwargs["random_state"] = seed + fold_idx
                _, _, _, pipe = loader_fn(str(csv_path), clf_cls(**kwargs))
                pipe.fit(X_df.iloc[tr_i], y_arr[tr_i])
                oof[va_i] = _apply_mask_to_pipeline(pipe, X_df.iloc[va_i], ds_key, rate, labs_only, rng)

            auc = round(float(roc_auc_score(y_arr, oof)), 4)
            brier = round(float(brier_score_loss(y_arr, oof)), 4)
            ece = expected_calibration_error(y_arr, oof, n_bins=10)
            ll = round(float(log_loss(y_arr, np.clip(oof, 1e-6, 1 - 1e-6))), 4)
            gate_block = _compliance_block_rate_for_mask(rate, labs_only, seed=seed)

            rows.append(
                {
                    "dataset_key": f"{ds_key} [SYNTHETIC]" if ds_key == "ed_triage" else ds_key,
                    "synthetic_cohort": ds_key == "ed_triage",
                    "scenario": label,
                    "mcar_dropout_rate": rate,
                    "labs_masked": labs_only,
                    "roc_auc": auc,
                    "brier_score": brier,
                    "ece": round(float(ece), 4),
                    "log_loss": ll,
                    "compliance_gate_fallback_pct": gate_block,
                }
            )

    _write_csv(t_dir / "robustness_missingness.csv", rows)

    # Multi-panel PNG figure showing discrimination, calibration & compliance threshold alignment
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    colors = {
        "heart_failure": "#0f766e",
        "diabetes_early": "#2563eb",
        "ckd": "#9333ea",
        "ed_triage [SYNTHETIC]": "#d97706",
    }

    for ds_lbl, col in colors.items():
        sub = [r for r in rows if r["dataset_key"] == ds_lbl and not r["labs_masked"]]
        x_pct = [r["mcar_dropout_rate"] * 100.0 for r in sub]
        axes[0].plot(x_pct, [r["roc_auc"] for r in sub], marker="o", label=ds_lbl, color=col, linewidth=2)
        axes[1].plot(x_pct, [r["brier_score"] for r in sub], marker="s", label=ds_lbl, color=col, linewidth=2)
        axes[2].plot(x_pct, [r["ece"] for r in sub], marker="^", label=ds_lbl, color=col, linewidth=2)

    for ax in axes:
        ax.axvline(
            50.0,
            color="#dc2626",
            linestyle="--",
            linewidth=1.3,
            label="Gate Threshold (50% missing)" if ax is axes[0] else None,
        )
        ax.set_xlabel("MCAR Input Missingness (%)")
        ax.set_xticks([0, 10, 20, 30, 40, 50])
        ax.grid(alpha=0.25)

    axes[0].set_ylabel("5-Fold OOF ROC-AUC")
    axes[0].set_title("Discrimination vs MCAR Missingness")
    axes[0].legend(fontsize=7.5)
    axes[1].set_ylabel("Brier Score (Lower Better)")
    axes[1].set_title("Brier Score Degradation")
    axes[2].set_ylabel("Expected Calibration Error (ECE)")
    axes[2].set_title("Calibration Error vs Missingness")
    fig.suptitle(
        "P10 Missingness Stress Test & Compliance Gate Alignment (Nazar 2026)", fontsize=12, fontweight="bold"
    )
    fig.tight_layout()
    fig.savefig(f_dir / "p10_missingness_stress.png", dpi=150)
    plt.close(fig)
    return rows


def export_p10_noise_summary(out_tables_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Summarize P7.9 bounded perturbation stability & noise audit metrics per disease."""
    t_dir = (PROJECT_ROOT / "reports" / "tables") if out_tables_dir is None else out_tables_dir
    nr = json.loads(
        (PROJECT_ROOT / "reports" / "metrics" / "noise_robustness.json").read_text(encoding="utf-8")
    )
    p7 = json.loads(
        (PROJECT_ROOT / "reports" / "metrics" / "p7_explainability_summary.json").read_text(encoding="utf-8")
    )
    alias = {
        "heart_failure": "pakistan_heart_failure",
        "diabetes_early": "early_stage_diabetes",
        "ckd": "chronic_kidney_disease",
        "ed_triage": "triage_acuity",
    }

    rows: List[Dict[str, Any]] = []
    for ds_key, legacy_id in alias.items():
        p7_st = p7[ds_key]["perturbation_stability"]
        rows.append(
            {
                "dataset_key": f"{ds_key} [SYNTHETIC]" if ds_key == "ed_triage" else ds_key,
                "protocol": "P7 Physiologic-Bounded Noise + Binary Flip",
                "noise_sigma": p7_st["noise_sd_fraction"],
                "binary_flip_prob": p7_st["binary_flip_prob"],
                "prediction_flip_rate": p7_st["mean_prediction_flip_rate"],
                "mean_abs_prob_delta": p7_st["mean_abs_prob_delta"],
                "top3_shap_jaccard_stability": p7_st["mean_top3_jaccard_stability"],
                "attribution_spearman_rho": p7_st["mean_attribution_spearman_rho"],
            }
        )
        for sig_key, metrics in nr[legacy_id].items():
            rows.append(
                {
                    "dataset_key": f"{ds_key} [SYNTHETIC]" if ds_key == "ed_triage" else ds_key,
                    "protocol": f"Legacy Gaussian Audit ({sig_key})",
                    "noise_sigma": metrics["sigma_multiplier"],
                    "binary_flip_prob": 0.0,
                    "prediction_flip_rate": metrics["mean_prediction_flip_rate"],
                    "mean_abs_prob_delta": metrics["mean_abs_prob_delta"],
                    "top3_shap_jaccard_stability": metrics["mean_top3_shap_jaccard_stability"],
                    "attribution_spearman_rho": None,
                }
            )
    _write_csv(t_dir / "robustness_noise_summary.csv", rows)
    return rows


def evaluate_p10_unit_error_injection(out_tables_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Inject realistic mg/dL<->umol/L creatinine and F<->C temperature errors against safety gates."""
    t_dir = (PROJECT_ROOT / "reports" / "tables") if out_tables_dir is None else out_tables_dir
    base = {
        "age": 60.0,
        "sys": 136.0,
        "dia": 84.0,
        "hr": 80.0,
        "spo2": 97.0,
        "creatinine": 1.2,
        "hba1c": 7.0,
        "fbg": 132.0,
        "lvef": 45.0,
        "temperature": 98.6,
    }
    scenarios = [
        ("Creatinine 1.2 mg/dL entered in umol/L (106.1)", {**base, "creatinine": 106.1}),
        ("Creatinine 2.4 mg/dL entered in umol/L (212.2)", {**base, "creatinine": 212.2}),
        ("Creatinine overlap edge 0.30 mg/dL as umol/L (26.5)", {**base, "creatinine": 26.5}),
        ("Creatinine reverse confusion 110 umol/L as 0.08 mg/dL", {**base, "creatinine": 0.08}),
        ("Temperature 37.2 C entered where 90-109 F expected", {**base, "temperature": 37.2}),
        ("Temperature double-converted F->F (209.5)", {**base, "temperature": 209.5}),
    ]
    rows: List[Dict[str, Any]] = []
    for name, payload in scenarios:
        comp = check_data_compliance(payload)
        susp = detect_unit_suspicion(payload)
        caught = (not comp["compliant"]) or (len(susp) > 0)
        rows.append(
            {
                "unit_error_scenario": name,
                "compliance_gate_blocked": not comp["compliant"],
                "compliance_out_of_range_count": len(comp["out_of_range"]),
                "unit_suspicion_warnings": "; ".join(susp) if susp else "None",
                "caught_by_safety_layer": bool(caught),
            }
        )
    _write_csv(t_dir / "robustness_unit_errors.csv", rows)
    return rows


def evaluate_p10_diabetes_prior_shift(
    target_prevalences: Sequence[float] = (0.05, 0.10, 0.25),
    out_tables_dir: Optional[Path] = None,
    out_figures_dir: Optional[Path] = None,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Evaluate Diabetes calibration-in-the-large before & after Bayes prior-shift adjustment."""
    t_dir = (PROJECT_ROOT / "reports" / "tables") if out_tables_dir is None else out_tables_dir
    f_dir = (PROJECT_ROOT / "reports" / "figures") if out_figures_dir is None else out_figures_dir
    from xgboost import XGBClassifier

    X_df, y_obj, _, _ = get_diabetes_data_and_pipeline(
        str(PROJECT_ROOT / "datasets" / "early_stage_diabetes.csv"),
        XGBClassifier(random_state=seed),
    )
    y_arr = np.asarray(y_obj, dtype=int)
    dup_groups = X_df.astype(str).agg("|".join, axis=1).tolist()
    sgkf = StratifiedGroupKFold(n_splits=5)

    oof = np.zeros(len(y_arr), dtype=float)
    for fold_idx, (tr_i, va_i) in enumerate(sgkf.split(X_df, y_arr, dup_groups)):
        clf = XGBClassifier(
            n_estimators=80,
            max_depth=3,
            learning_rate=0.08,
            eval_metric="logloss",
            random_state=seed + fold_idx,
        )
        _, _, _, pipe = get_diabetes_data_and_pipeline(
            str(PROJECT_ROOT / "datasets" / "early_stage_diabetes.csv"), clf
        )
        pipe.fit(X_df.iloc[tr_i], y_arr[tr_i])
        oof[va_i] = pipe.predict_proba(X_df.iloc[va_i])[:, 1]

    pi_train = float(np.mean(y_arr))
    rows: List[Dict[str, Any]] = []

    for pi_t in target_prevalences:
        # Construct sample weights so reweighted empirical target prevalence == pi_t exactly
        n_pos = max(float(np.sum(y_arr == 1)), 1.0)
        n_neg = max(float(np.sum(y_arr == 0)), 1.0)
        w = np.where(y_arr == 1, float(pi_t) / n_pos, (1.0 - float(pi_t)) / n_neg)
        w = w / np.sum(w)

        p_adj = np.array(
            [adjust_probability_prior_shift(float(p), pi_train, float(pi_t)) for p in oof], dtype=float
        )

        for label, probs in [("Unadjusted (Hospital 61.5%)", oof), ("Prior-Shift Adjusted", p_adj)]:
            mean_p = float(np.sum(w * probs))
            citl_err = abs(mean_p - float(pi_t))
            w_brier = float(np.sum(w * ((probs - y_arr) ** 2)))
            w_ll = float(
                -np.sum(
                    w
                    * (
                        y_arr * np.log(np.clip(probs, 1e-6, 1 - 1e-6))
                        + (1 - y_arr) * np.log(np.clip(1 - probs, 1e-6, 1 - 1e-6))
                    )
                )
            )
            rows.append(
                {
                    "dataset_key": "diabetes_early",
                    "target_prevalence_pct": round(float(pi_t) * 100.0, 1),
                    "strategy": label,
                    "train_prevalence_pct": round(pi_train * 100.0, 2),
                    "weighted_mean_predicted_pct": round(mean_p * 100.0, 2),
                    "calibration_in_the_large_abs_err": round(citl_err, 4),
                    "weighted_brier_score": round(w_brier, 4),
                    "weighted_log_loss": round(w_ll, 4),
                }
            )

    _write_csv(t_dir / "robustness_prior_shift.csv", rows)

    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    t_vals = [float(p) * 100.0 for p in target_prevalences]
    unadj_means = [r["weighted_mean_predicted_pct"] for r in rows if r["strategy"].startswith("Unadjusted")]
    adj_means = [r["weighted_mean_predicted_pct"] for r in rows if r["strategy"].startswith("Prior-Shift")]
    x_pos = np.arange(len(t_vals))
    w_bar = 0.26
    ax.bar(x_pos - w_bar, t_vals, width=w_bar, label="True Target Prevalence (%)", color="#0f172a")
    ax.bar(x_pos, unadj_means, width=w_bar, label="Unadjusted Hospital Model Mean Pred (%)", color="#ef4444")
    ax.bar(
        x_pos + w_bar,
        adj_means,
        width=w_bar,
        label="Bayes Prior-Shift Adjusted Mean Pred (%)",
        color="#0d9488",
    )
    ax.set_xticks(x_pos)
    ax.set_xticklabels([f"{v:.0f}% Prevalence" for v in t_vals])
    ax.set_ylabel("Mean Predicted Risk / Target Rate (%)")
    ax.set_title("Diabetes Prior-Shift Recalibration: Calibration-in-the-Large (Sylhet -> BHU Priors)")
    ax.legend(fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(f_dir / "p10_prior_shift_calibration.png", dpi=150)
    plt.close(fig)
    return rows


def export_p10_cross_model_and_seed_sensitivity(
    out_tables_dir: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Summarize cross-seed & cross-model-family dispersion across all executed P5 runs."""
    t_dir = (PROJECT_ROOT / "reports" / "tables") if out_tables_dir is None else out_tables_dir
    rows: List[Dict[str, Any]] = []
    for path_str in sorted(glob.glob(str(PROJECT_ROOT / "reports" / "metrics" / "*_*_run.json"))):
        r = json.loads(Path(path_str).read_text(encoding="utf-8"))
        aucs = np.asarray(r.get("per_seed_roc_aucs", []), dtype=float)
        losses = np.asarray(r.get("per_seed_log_losses", []), dtype=float)
        pm = r["pooled_metrics"]
        ds_k = r["dataset_key"]
        rows.append(
            {
                "dataset_key": f"{ds_k} [SYNTHETIC]" if ds_k == "ed_triage" else ds_k,
                "model_key": r["model_key"],
                "n_seeds": len(aucs),
                "nested_cv_auc_mean": r["nested_cv_roc_auc_mean"],
                "seed_auc_sd": round(float(np.std(aucs, ddof=1)), 4) if len(aucs) > 1 else 0.0,
                "seed_auc_range": round(float(np.max(aucs) - np.min(aucs)), 4) if len(aucs) else 0.0,
                "nested_cv_logloss_mean": r["nested_cv_log_loss_mean"],
                "seed_logloss_sd": round(float(np.std(losses, ddof=1)), 4) if len(losses) > 1 else 0.0,
                "pooled_brier": pm["brier_score"],
                "pooled_ece": pm["ece"],
            }
        )
    _write_csv(t_dir / "robustness_model_family_spread.csv", rows)
    return rows


def export_p10_limitations_table(out_tables_dir: Optional[Path] = None) -> List[Dict[str, str]]:
    """Export curated cohort and validation limitations register to CSV."""
    t_dir = (PROJECT_ROOT / "reports" / "tables") if out_tables_dir is None else out_tables_dir
    _write_csv(t_dir / "robustness_limitations.csv", LIMITATIONS_RECORDS)  # type: ignore[arg-type]
    return LIMITATIONS_RECORDS


def run_p10_robustness_suite(
    out_metrics_dir: Optional[Path] = None,
    out_tables_dir: Optional[Path] = None,
    out_figures_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute complete Phase P10 stress tests, unit checks, prior-shift, spread & limitations exports."""
    seed = get_global_seed()
    m_dir = (PROJECT_ROOT / "reports" / "metrics") if out_metrics_dir is None else out_metrics_dir
    t_dir = (PROJECT_ROOT / "reports" / "tables") if out_tables_dir is None else out_tables_dir
    f_dir = (PROJECT_ROOT / "reports" / "figures") if out_figures_dir is None else out_figures_dir
    m_dir.mkdir(parents=True, exist_ok=True)

    miss_rows = evaluate_p10_missingness_and_labs_stress(
        out_tables_dir=t_dir, out_figures_dir=f_dir, seed=seed
    )
    noise_rows = export_p10_noise_summary(out_tables_dir=t_dir)
    unit_rows = evaluate_p10_unit_error_injection(out_tables_dir=t_dir)
    ps_rows = evaluate_p10_diabetes_prior_shift(out_tables_dir=t_dir, out_figures_dir=f_dir, seed=seed)
    spread_rows = export_p10_cross_model_and_seed_sensitivity(out_tables_dir=t_dir)
    lim_rows = export_p10_limitations_table(out_tables_dir=t_dir)

    summary: Dict[str, Any] = {
        "missingness_stress_rows": len(miss_rows),
        "mcar_50pct_compliance_block_pct": next(
            (r["compliance_gate_fallback_pct"] for r in miss_rows if r["scenario"] == "MCAR 50%"), 0.0
        ),
        "noise_summary_rows": len(noise_rows),
        "unit_error_scenarios_tested": len(unit_rows),
        "unit_errors_caught_count": sum(1 for r in unit_rows if r["caught_by_safety_layer"]),
        "prior_shift_evaluations": ps_rows,
        "model_family_seed_spread_rows": len(spread_rows),
        "limitations_documented": len(lim_rows),
        "generated_tables": [
            "reports/tables/robustness_missingness.csv",
            "reports/tables/robustness_noise_summary.csv",
            "reports/tables/robustness_unit_errors.csv",
            "reports/tables/robustness_prior_shift.csv",
            "reports/tables/robustness_model_family_spread.csv",
            "reports/tables/robustness_limitations.csv",
        ],
        "generated_figures": [
            "reports/figures/p10_missingness_stress.png",
            "reports/figures/p10_prior_shift_calibration.png",
        ],
    }
    (m_dir / "p10_robustness_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


__all__ = [
    "LIMITATIONS_RECORDS",
    "evaluate_p10_diabetes_prior_shift",
    "evaluate_p10_missingness_and_labs_stress",
    "evaluate_p10_unit_error_injection",
    "export_p10_cross_model_and_seed_sensitivity",
    "export_p10_limitations_table",
    "export_p10_noise_summary",
    "run_gaussian_noise_audit",
    "run_missingness_stress_test",
    "run_p10_robustness_suite",
]
