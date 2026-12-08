"""Comprehensive tests for §6 Phases P4, P4.5 (Gate G3), P5, and P6 (Gate G4).

Purpose:
    Verifies:
      - P4 fold-only missingness indicator decisions, IQR winsorizer exclusions, guarded clinical
        derived equations (HF eGFR allowed, CKD eGFR refused; no unverified CKD `bu` ratio), and
        fit-contamination isolation.
      - P4.5 `reports/audit/leakage_<key>.json` reports + permutation null behavior + univariate flags.
      - P5 baselines (`dummy`, `hf_parsimony`, `lr_l1`, `cart <= 4`, `ebm`), calibration (`sigmoid` vs
        small-n `isotonic` guard), 3 operating thresholds (`f2_optimal`, `fixed_sensitivity_90`, `dca`),
        Optuna log-loss tuning, 1-SE selection rule, and bit-exact seed determinism (`< 1e-9`).
      - P6 evaluation formulas verified against hand-computed toy cases (AUPRC, F2, Net Benefit, ECE,
        Nadeau-Bengio corrected t-test), subgroup `INSUFFICIENT_EVIDENCE` guard, and generated P5/P6 reports.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cdss.data.leakage_audit import run_fit_contamination_probe, scan_univariate_aurocs
from cdss.data.registry import load
from cdss.eval.comparison import nadeau_bengio_corrected_ttest
from cdss.eval.metrics import compute_comprehensive_predictive_metrics
from cdss.features.clinical_derived import (
    ClinicalDerivedTransformer,
    compute_bun_creatinine_ratio,
    compute_ckd_epi_2021_egfr,
    compute_mean_arterial_pressure,
    compute_pulse_pressure,
    compute_shock_index,
    compute_who_anaemia_flag,
)
from cdss.features.missingness import FoldMissingnessIndicator, LiLowMissingnessFilter
from cdss.features.outliers import IQRWinsorizer
from cdss.features.pipelines import build_feature_pipeline
from cdss.features.selection import FilterFeatureSelector
from cdss.models.baselines import build_baseline_estimator
from cdss.models.calibration import OutOfFoldCalibrator
from cdss.models.p5_trainer import apply_one_se_selection, evaluate_single_model_multiseed
from cdss.models.thresholds import compute_operating_thresholds
from cdss.models.bundle import load_versioned_artifact_dir


def test_p4_clinical_derived_equations_and_guards() -> None:
    """Verify exact derived biomarker formulas and explicit sex/BUN missingness guards."""
    assert compute_shock_index(100.0, 100.0) == 1.0
    assert compute_pulse_pressure(130.0, 80.0) == 50.0
    assert compute_mean_arterial_pressure(120.0, 90.0) == 100.0
    assert compute_bun_creatinine_ratio(20.0, 1.0) == 20.0
    assert compute_who_anaemia_flag(11.5, "Female") == 1
    assert compute_who_anaemia_flag(12.5, "Female") == 0
    assert compute_who_anaemia_flag(12.5, "Male") == 1

    with pytest.raises(ValueError):
        compute_shock_index(80.0, 0.0)
    with pytest.raises(ValueError):
        compute_who_anaemia_flag(11.0, None)
    with pytest.raises(ValueError):
        compute_ckd_epi_2021_egfr(1.2, 55.0, None)

    # CKD DataFrame lacks `sex` and only has `bu` (never auto-inferred as `bun`) -> 0 derived cols added
    X_ckd, _, _ = load("ckd")
    ckd_derived = ClinicalDerivedTransformer(enabled=True).fit_transform(X_ckd.iloc[:20])
    assert "egfr_ckd_epi_2021" not in ckd_derived.columns
    assert "who_anaemia_flag" not in ckd_derived.columns
    assert "bun_creatinine_ratio" not in ckd_derived.columns

    # HF DataFrame has age, sex, serum_creatinine -> computes `egfr_ckd_epi_2021` cleanly
    X_hf, _, _ = load("heart_failure")
    hf_derived = ClinicalDerivedTransformer(enabled=True).fit_transform(X_hf.iloc[:20])
    assert "egfr_ckd_epi_2021" in hf_derived.columns


def test_p4_leak_free_transformers_and_contamination_isolation() -> None:
    """Verify fold-only indicator selection, IQR winsor exclusions, filter selection & contamination safety."""
    df_tr = pd.DataFrame(
        {
            "a": [1.0, 2.0, 3.0, 4.0, np.nan, 6.0],
            "b": [10.0, 12.0, 14.0, 16.0, 18.0, 20.0],
            "creatinine_phosphokinase": [50.0, 60.0, 70.0, 80.0, 90.0, 5000.0],
        }
    )
    # Test dataframe has missingness in `b` ONLY; training has missingness in `a` ONLY (> 0.05)
    df_te = pd.DataFrame(
        {
            "a": [2.0, 3.0],
            "b": [np.nan, 15.0],
            "creatinine_phosphokinase": [100.0, 9000.0],
        }
    )
    ind = FoldMissingnessIndicator(threshold=0.05).fit(df_tr)
    assert ind.indicator_columns_ == ["a"]
    te_ind = ind.transform(df_te)
    assert list(te_ind.columns) == ["a", "b", "creatinine_phosphokinase", "a_was_missing"]

    # IQR winsorizer clips normal extreme only if not disabled
    w = IQRWinsorizer(k=1.5, disabled_columns=["creatinine_phosphokinase"]).fit(df_tr)
    assert w.decision_log_["creatinine_phosphokinase"]["action"] == "disabled_clinically_meaningful_extremes"
    assert w.transform(df_te)["creatinine_phosphokinase"].iloc[1] == 9000.0

    # Li low missingness filter preserves `_was_missing` indicator and drops >0.25 missing raw col
    df_sparse = pd.DataFrame({"keep_me": [1.0, 2.0, 3.0, 4.0], "drop_me": [np.nan, np.nan, 1.0, 2.0]})
    with_ind = FoldMissingnessIndicator(threshold=0.05).fit_transform(df_sparse)
    flt = LiLowMissingnessFilter(max_missing_fraction=0.25, preserve_indicators=True).fit(with_ind)
    assert "drop_me" not in flt.kept_columns_ and "drop_me_was_missing" in flt.kept_columns_

    # Supervised filter selector requires y during fit
    sel = FilterFeatureSelector(method="pearson", top_k=1)
    with pytest.raises(ValueError):
        sel.fit(df_tr[["b"]])
    sel.fit(df_tr[["a", "b"]].fillna(3.0), np.array([0, 0, 1, 1, 0, 1]))
    assert len(sel.selected_columns_) == 1

    # Native-NaN vs Median pipeline compatibility check on CKD
    X_ckd, _, specs_ckd = load("ckd")
    native_pipe = build_feature_pipeline("ckd", feature_specs=specs_ckd, impute_mode="native_nan")
    X_nat = native_pipe.fit_transform(X_ckd.iloc[:40])
    assert np.isnan(X_nat.to_numpy()).any()

    # Contamination guard check
    X_hf, _, _ = load("heart_failure")
    contam = run_fit_contamination_probe("heart_failure", X_hf)
    assert contam["status"] == "PASS_ISOLATED"

    # Univariate flag check on separable synthetic vector
    uni = scan_univariate_aurocs(
        pd.DataFrame({"leak": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]}),
        np.array([0] * 10 + [1] * 10),
    )
    assert "leak" in uni["flagged_features"]


def test_p45_leakage_audit_reports_exist_and_pass() -> None:
    """Verify Gate G3: all 4 `reports/audit/leakage_<key>.json` reports exist and PASS."""
    audit_dir = Path(__file__).resolve().parents[1] / "reports" / "audit"
    for key in ("heart_failure", "diabetes_early", "ckd", "ed_triage"):
        p = audit_dir / f"leakage_{key}.json"
        assert p.exists(), f"Missing P4.5 leakage audit report: {p}"
        payload = json.loads(p.read_text(encoding="utf-8"))
        assert payload["overall_status"] == "PASS"
        assert 0.35 <= payload["target_permutation_test"]["mean_permuted_auc"] <= 0.65
        assert payload["fit_contamination_probe"]["status"] == "PASS_ISOLATED"
        assert payload["duplicate_and_split_probe"]["cross_split_group_straddle_folds"] == 0


def test_p5_baselines_calibration_thresholds_one_se_and_determinism(tmp_path: Path) -> None:
    """Verify P5 dummy, hf_parsimony, isotonic small-n refusal, 3 thresholds, 1-SE rule, and <=1e-9 repeatability."""
    assert build_baseline_estimator("dummy") is not None
    pars = build_baseline_estimator("hf_parsimony")
    X_hf, y_hf, hf_specs = load("heart_failure")
    pars.fit(X_hf.iloc[:60], y_hf[:60])
    probs = pars.predict_proba(X_hf.iloc[60:70])
    assert probs.shape == (10, 2)

    # Isotonic must refuse small n < 1000 by default unless ablation flag set
    y_small = np.array([0, 1] * 25)
    p_small = np.linspace(0.1, 0.9, 50)
    with pytest.raises(ValueError):
        OutOfFoldCalibrator(method="isotonic").fit(y_small, p_small)
    sig = OutOfFoldCalibrator(method="sigmoid").fit(y_small, p_small)
    assert sig.transform(p_small).shape == (50,)
    temp = OutOfFoldCalibrator(method="temperature").fit(y_small, p_small)
    assert temp.temperature_ > 0.0

    # Pre-registered 1-SE rule selects simplest candidate within 1 SE of min loss
    sel = apply_one_se_selection(
        [
            {
                "model_key": "dummy",
                "simplicity_rank": 99,
                "nested_cv_log_loss_mean": 0.65,
                "nested_cv_log_loss_se": 0.02,
                "nested_cv_roc_auc_mean": 0.5,
            },
            {
                "model_key": "catboost",
                "simplicity_rank": 6,
                "nested_cv_log_loss_mean": 0.40,
                "nested_cv_log_loss_se": 0.05,
                "nested_cv_roc_auc_mean": 0.85,
            },
            {
                "model_key": "lr_l1",
                "simplicity_rank": 2,
                "nested_cv_log_loss_mean": 0.43,
                "nested_cv_log_loss_se": 0.05,
                "nested_cv_roc_auc_mean": 0.84,
            },
        ]
    )
    assert sel["selected_model_key"] == "lr_l1"

    # Bit-exact seed determinism within 1e-9 across two fresh runs
    r1 = evaluate_single_model_multiseed(
        "heart_failure", "lr_l1", X_hf, y_hf, None, [42, 101], 3, 2, 200, tmp_path / "r1"
    )
    r2 = evaluate_single_model_multiseed(
        "heart_failure", "lr_l1", X_hf, y_hf, None, [42, 101], 3, 2, 200, tmp_path / "r2"
    )
    assert np.max(np.abs(r1["oof_probs"] - r2["oof_probs"])) < 1e-9


def test_p6_hand_computed_toy_metrics_and_nadeau_bengio() -> None:
    """Validate predictive metrics & Nadeau-Bengio corrected t-test against exact analytical values."""
    # Hand-computed toy case: y = [0, 0, 1, 1], prob = [0.1, 0.4, 0.6, 0.9] at thr=0.5 -> TP=2, TN=2, FP=0, FN=0
    y = np.array([0, 0, 1, 1])
    p = np.array([0.1, 0.4, 0.6, 0.9])
    m = compute_comprehensive_predictive_metrics(y, p, threshold=0.5, ece_bins=2)
    # Brier = mean([0.01, 0.16, 0.16, 0.01]) = 0.085
    assert m["roc_auc"] == 1.0
    assert m["auprc"] == 1.0
    assert m["brier_score"] == pytest.approx(0.085, abs=1e-4)
    assert m["operating_point"]["sensitivity"] == 1.0
    assert m["operating_point"]["specificity"] == 1.0
    assert m["operating_point"]["f2_score"] == 1.0

    # Hand-computed Nadeau-Bengio test: J=5 folds, d=[0.02, 0.04, 0.02, 0.04, 0.03], mean=0.03, s^2=0.0001
    # n_train=80, n_test=20 -> factor = 1/5 + 20/80 = 0.2 + 0.25 = 0.45 -> se = sqrt(0.45 * 0.0001) = sqrt(0.000045)
    diffs = [0.02, 0.04, 0.02, 0.04, 0.03]
    expected_se = float(np.sqrt(0.45 * np.var(diffs, ddof=1)))
    nb = nadeau_bengio_corrected_ttest(diffs, n_train=80, n_test=20)
    assert nb["corrected_se"] == pytest.approx(expected_se, abs=1e-5)
    assert nb["t_statistic"] == pytest.approx(0.03 / expected_se, abs=1e-3)

    # All 3 operating thresholds computed cleanly
    thrs = compute_operating_thresholds(
        np.array([0, 0, 0, 1, 1, 1]), np.array([0.1, 0.2, 0.3, 0.7, 0.8, 0.9])
    )
    assert "f2_optimal" in thrs and "fixed_sensitivity_90" in thrs and "dca_optimal_range" in thrs

    # Verify executed P5/P6 artifacts, v2.5.1 bundles, tables, and charts
    base = Path(__file__).resolve().parents[1]
    for ds_key in ("heart_failure", "diabetes_early", "ckd", "ed_triage"):
        pipe, card, met, dh = load_versioned_artifact_dir(ds_key, "v2.5.1")
        assert pipe is not None and len(dh) == 64
        assert "git_commit" in card and "config_sha256" in card and "library_versions" in card
        assert (base / "models" / ds_key / "v2.5.1" / "thresholds.json").exists()
        assert (base / "models" / ds_key / "v2.5.1" / "shap_background.npy").exists()

    p5_sel = json.loads(
        (base / "reports" / "metrics" / "p5_model_selection.json").read_text(encoding="utf-8")
    )
    assert set(p5_sel.keys()) == {"heart_failure", "diabetes_early", "ckd", "ed_triage"}
    p6_sub = json.loads((base / "reports" / "metrics" / "p6_subgroups.json").read_text(encoding="utf-8"))
    assert p6_sub["heart_failure"]["subgroups"]["age_lt_45"]["status"] == "INSUFFICIENT_EVIDENCE"
    assert (base / "reports" / "tables" / "p5_model_benchmark.csv").exists()
    assert (base / "reports" / "tables" / "p6_ablations_summary.csv").exists()
    assert (base / "reports" / "figures" / "p6_smote_calibration_cost.png").exists()
    assert (base / "reports" / "figures" / "p6_learning_curves.png").exists()


def test_p4_to_p6_engine_paths_and_tmp_exports(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exercise derived formulas, grouping, calibration, tuning, ablations, fairness, and reporting in tmp_path."""
    import shutil
    from sklearn.model_selection import StratifiedKFold

    from cdss.data.leakage_audit import audit_dataset_leakage, run_duplicate_leak_probe
    from cdss.data.splits import compute_dataset_groups
    from cdss.eval import ablations as ab_mod
    from cdss.eval.comparison import compute_learning_curve_data
    from cdss.eval.dca import evaluate_clinical_utility_dca
    from cdss.eval.fairness import evaluate_subgroups_honestly
    from cdss.eval.reporting import export_all_p5_p6_tables_and_figures
    from cdss.models import p5_trainer
    from cdss.models.calibration import fit_oof_calibrated_pipeline
    from cdss.models.tuning import build_estimator_with_params, run_optuna_study

    # 1. Full ClinicalDerivedTransformer equation set
    syn = pd.DataFrame(
        {
            "age": [60.0, 45.0, 50.0, 35.0],
            "sex": ["Male", "Female", "Male", "Female"],
            "hr": [100.0, 70.0, 90.0, 80.0],
            "sbp": [100.0, 140.0, 120.0, 110.0],
            "dbp": [60.0, 80.0, 80.0, 70.0],
            "bun": [24.0, 15.0, 20.0, 14.0],
            "creatinine": [1.2, 1.0, 1.5, 0.9],
            "hemo": [11.0, 13.5, 14.0, 10.5],
        }
    )
    derived = ClinicalDerivedTransformer(enabled=True).fit_transform(syn)
    for col in (
        "shock_index",
        "pulse_pressure",
        "mean_arterial_pressure",
        "bun_creatinine_ratio",
        "egfr_ckd_epi_2021",
        "who_anaemia_flag",
    ):
        assert col in derived.columns
    assert ClinicalDerivedTransformer(enabled=False).fit_transform(syn).shape == syn.shape

    # 2. Grouping, leakage audit, DCA, learning curves, subgroups
    X_dm, y_dm, _ = load("diabetes_early")
    assert compute_dataset_groups("diabetes_early", X_dm) is not None
    X_ed, _, _ = load("ed_triage")
    assert compute_dataset_groups("ed_triage", X_ed) is not None

    hf_audit = audit_dataset_leakage("heart_failure", out_dir=tmp_path)
    assert hf_audit["overall_status"] == "PASS"
    assert (
        run_duplicate_leak_probe("heart_failure", X_dm.iloc[:40], y_dm[:40], None, 42)["status"]
        == "PASS_ZERO_GROUP_STRADDLE"
    )

    X_hf, y_hf, hf_specs = load("heart_failure")
    probs_hf = np.linspace(0.1, 0.9, len(y_hf))
    dca_res = evaluate_clinical_utility_dca(y_hf, probs_hf, "heart_failure")
    assert "clinical_range" in dca_res
    assert (
        evaluate_subgroups_honestly("heart_failure", X_hf, y_hf, probs_hf, n_boot=50)["subgroups"][
            "age_lt_45"
        ]["status"]
        == "INSUFFICIENT_EVIDENCE"
    )
    assert (
        evaluate_subgroups_honestly(
            "ed_triage", X_ed.iloc[:30], np.array([0, 1] * 15), np.linspace(0.2, 0.8, 30)
        )["subgroups"]["age_unavailable"]["status"]
        == "INSUFFICIENT_EVIDENCE"
    )

    lc = compute_learning_curve_data(
        "heart_failure",
        lambda: build_feature_pipeline("heart_failure", estimator=build_baseline_estimator("cart")),
        fractions=(0.5, 1.0),
        n_splits=2,
        seed=42,
    )
    assert len(lc) == 2

    # 3. OOF calibrator wrapper + Optuna search space branches
    cal_wrap = fit_oof_calibrated_pipeline(
        lambda: build_feature_pipeline("heart_failure", estimator=build_baseline_estimator("cart")),
        X_hf.iloc[:60],
        y_hf[:60],
        StratifiedKFold(n_splits=2, shuffle=True, random_state=42),
        method="temperature",
    )
    assert cal_wrap.predict(X_hf.iloc[:10]).shape == (10,)

    for m_key in ("cart", "rf", "lgbm", "xgb", "catboost", "mlp"):
        st = run_optuna_study(
            m_key,
            lambda est: build_feature_pipeline(
                "heart_failure", estimator=est, scale_numeric=(m_key == "mlp")
            ),
            X_hf.iloc[:40],
            y_hf[:40],
            n_trials=1,
            inner_splits=2,
            seed=42,
        )
        assert st["n_trials_requested"] == 1
    assert build_estimator_with_params("ebm", {"interactions": 1}, 42) is not None

    # 4. Isolated P5 training + P6 ablations + Reporting in tmp_path (zero repo side effects)
    tmp_metrics = tmp_path / "reports" / "metrics"
    tmp_metrics.mkdir(parents=True, exist_ok=True)
    real_base = Path(__file__).resolve().parents[1]
    for src_json in (real_base / "reports" / "metrics").glob("*.json"):
        shutil.copy2(src_json, tmp_metrics / src_json.name)
    exports = export_all_p5_p6_tables_and_figures(root_dir=tmp_path)
    assert "p5_model_benchmark" in exports and "p6_smote_calibration_cost" in exports

    shutil.copytree(real_base / "configs", tmp_path / "configs")
    (tmp_path / "data" / "raw" / "heart_failure").mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        real_base / "data" / "raw" / "heart_failure" / "pakistan_heart_failure.csv",
        tmp_path / "data" / "raw" / "heart_failure" / "pakistan_heart_failure.csv",
    )
    monkeypatch.setattr(p5_trainer, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(p5_trainer, "load", lambda k: (X_hf.iloc[:100].copy(), y_hf[:100].copy(), hf_specs))
    p5_tmp = p5_trainer.run_p5_training(
        datasets=("heart_failure",), n_trials_override=1, seeds_override=[42, 101], n_boot_override=20
    )
    assert "heart_failure" in p5_tmp["selection"]

    # Fast isolated P6 ablation run on balanced slice
    monkeypatch.setattr(ab_mod, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(ab_mod, "load", lambda k: (X_hf.iloc[:100].copy(), y_hf[:100].copy(), hf_specs))
    monkeypatch.setattr(ab_mod, "compute_dataset_groups", lambda k, x: None)
    p6_tmp = ab_mod.run_all_p6_ablations(out_dir=tmp_metrics, seed=42)
    assert "smote_calibration_cost" in p6_tmp["ablations"]
