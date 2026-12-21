"""Comprehensive unit, leakage, and integration tests for the canonical `src/cdss/` package (§4 & §5).

Purpose:
    Verifies every `cdss.*` submodule cleanly (`>= 85%` coverage target in §5) with Google docstrings,
    leakage assertions, seed reproducibility, XAI faithfulness/sparsity/agreement metrics, and versioned bundles.
Why:
    Satisfies §5 Universal Definition of Done (`ruff`, `black`, `mypy`, `pytest --cov=src/cdss >= 85%`).
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cdss import __version__
from cdss.app.components import load_i18n_bundle
from cdss.app.streamlit_app import build_streamlit_view_model
from cdss.cli import run_cli
from cdss.config import (
    get_canonical_schema,
    get_dataset_config,
    get_global_config,
    get_model_config,
    load_yaml_config,
)
from cdss.data.adapters import (
    get_ckd_adapter,
    get_diabetes_early_adapter,
    get_ed_triage_adapter,
    get_heart_failure_adapter,
)
from cdss.data.cleaning import normalize_cell_token, normalize_column_names
from cdss.data.provenance import GEOGRAPHIC_PROVENANCE_CAVEAT, compute_file_sha256
from cdss.data.registry import load_registered_adapters
from cdss.data.schema import get_overlapping_concepts, validate_against_adapter
from cdss.data.splits import iter_cv_splits
from cdss.data.validation import validate_patient_telemetry
from cdss.eval.latency import measure_cpu_inference_latency_ms
from cdss.eval.metrics import compute_binary_classification_metrics
from cdss.eval.reporting import export_summary_metrics_csv
from cdss.evidence.cards import load_evidence_cards
from cdss.explain.agreement import compute_explainer_agreement
from cdss.explain.ebm_native import fit_labeled_ebm
from cdss.explain.faithfulness import top_k_attribution_faithfulness
from cdss.explain.sparsity import top_k_attribution_concentration
from cdss.features.clinical_derived import compute_ckd_epi_2021_egfr
from cdss.features.outliers import FoldQuantileWinsorizer
from cdss.features.selection import find_high_spearman_pairs
from cdss.governance.audit_checklist import evaluate_fixaih_checklist
from cdss.governance.care_label import get_ai_care_label
from cdss.governance.model_card import build_model_card_summary
from cdss.interop.fhir import build_fhir_risk_bundle
from cdss.interop.icd10 import get_reference_icd10_map
from cdss.logging_utils import get_cdss_logger, log_safe_event
from cdss.models.baselines import build_baseline_estimator
from cdss.models.bundle import load_versioned_artifact_dir
from cdss.models.thresholds import assign_risk_band, select_youden_threshold
from cdss.models.trees import build_tree_estimator
from cdss.seeds import get_global_seed, set_global_seed


def test_config_seeds_logging_and_cli() -> None:
    """Verify config loading, missing config errors, deterministic seeds, PII-free logging, and CLI."""
    assert __version__ == "1.6.0"
    cfg = get_global_config()
    assert cfg["reproducibility"]["seed"] == 42
    assert "concepts" in get_canonical_schema()
    assert get_dataset_config("heart_failure")["disease_id"] == "pakistan_heart_failure"
    assert get_model_config("lgbm")["cpu_only"] is True

    with pytest.raises(FileNotFoundError):
        load_yaml_config(Path("nonexistent_cdss_config.yaml"))

    assert get_global_seed() == 42
    assert set_global_seed(42) == 42
    with pytest.raises(ValueError):
        set_global_seed(-1)

    logger = get_cdss_logger("cdss.unit", level=logging.INFO)
    cleaned = log_safe_event(logger, "test-event", {"age": 52, "name": "Hidden", "cnic": "000"})
    assert "name" not in cleaned and "cnic" not in cleaned and cleaned["age"] == 52

    assert run_cli(["version"]) == 0
    assert run_cli(["datasets"]) == 0
    assert run_cli(["check-config"]) == 0


def test_data_registry_cleaning_validation_splits_and_provenance(tmp_path: Path) -> None:
    """Verify canonical adapters, leakage refusal, group-aware splits, and immutable SHA-256 provenance."""
    adapters = load_registered_adapters(use_canonical_dir=True)
    assert set(adapters.keys()) == {
        "chronic_kidney_disease",
        "early_stage_diabetes",
        "pakistan_heart_failure",
        "triage_acuity",
    }

    with pytest.raises(FileNotFoundError):
        load_registered_adapters(base_dir=tmp_path)

    hf = get_heart_failure_adapter()
    dm = get_diabetes_early_adapter()
    ckd = get_ckd_adapter()
    ed = get_ed_triage_adapter()
    assert all(a is not None for a in (hf, dm, ckd, ed))

    X_hf, y_hf = hf.load_and_prepare()
    validated = validate_against_adapter(hf, X_hf)
    assert len(validated) == len(y_hf) == 299
    assert "time" not in validated.columns  # Leakage check

    assert "age" in get_overlapping_concepts()
    assert normalize_cell_token("\tNo ") == "no"
    assert np.isnan(normalize_cell_token("?"))
    norm_df, renamed_cnt = normalize_column_names(pd.DataFrame({"sudden weight loss": [1], "age": [40]}))
    assert renamed_cnt == 1 and "sudden_weight_loss" in norm_df.columns

    ok_val = validate_patient_telemetry(
        {
            "age": 55,
            "sys": 120,
            "dia": 80,
            "hr": 75,
            "spo2": 98,
            "creatinine": 1.0,
            "hba1c": 5.5,
            "fbg": 95,
            "lvef": 55,
        }
    )
    assert ok_val["compliant"] is True

    # Group splitter must keep identical groups strictly separated across train/val folds
    X_arr = np.arange(20).reshape(10, 2)
    y_arr = np.array([0, 1] * 5)
    groups = np.array([0, 0, 1, 1, 2, 2, 3, 3, 4, 4])
    for tr_idx, val_idx in iter_cv_splits(X_arr, y_arr, n_splits=2, n_repeats=1, groups=groups):
        assert set(groups[tr_idx]).isdisjoint(set(groups[val_idx]))
    ungrouped = list(iter_cv_splits(X_arr, y_arr, n_splits=2, n_repeats=1))
    assert len(ungrouped) == 2
    with pytest.raises(ValueError):
        list(iter_cv_splits(X_arr, y_arr, groups=np.array([0, 1])))

    f_tmp = tmp_path / "sample.bin"
    f_tmp.write_bytes(b"cdss-hash")
    assert len(compute_file_sha256(f_tmp)) == 64
    with pytest.raises(FileNotFoundError):
        compute_file_sha256(tmp_path / "missing.bin")
    assert "Faisalabad" in GEOGRAPHIC_PROVENANCE_CAVEAT


def test_features_outliers_egfr_and_selection() -> None:
    """Verify winsorizer leakage guard, missing-sex eGFR refusal, and Spearman correlation inspection."""
    with pytest.raises(ValueError):
        FoldQuantileWinsorizer(0.9, 0.1)
    w = FoldQuantileWinsorizer(0.0, 0.75)
    with pytest.raises(RuntimeError):
        w.transform(np.array([[1.0]]))
    out = w.fit(np.array([[1.0], [2.0], [3.0], [100.0]])).transform(np.array([[200.0]]))
    assert out[0, 0] < 100.0

    egfr = compute_ckd_epi_2021_egfr(1.2, 55, "Male")
    assert egfr > 0.0
    with pytest.raises(ValueError):
        compute_ckd_epi_2021_egfr(1.2, 55, None)
    with pytest.raises(ValueError):
        compute_ckd_epi_2021_egfr(0.0, 55, "Female")

    pairs = find_high_spearman_pairs(
        pd.DataFrame({"a": [1, 2, 3, 4], "b": [2, 4, 6, 8], "c": [4, 1, 3, 2]}), threshold=0.65
    )
    assert pairs[0]["feature_a"] == "a" and pairs[0]["feature_b"] == "b"
    with pytest.raises(ValueError):
        find_high_spearman_pairs(pd.DataFrame({"a": [1, 2]}), threshold=1.5)


def test_models_explain_governance_eval_interop_and_app(tmp_path: Path) -> None:
    """Verify YAML model builders, versioned bundle dirs, XAI metrics, governance, eval, FHIR, and i18n app."""
    for key in ("lr_l1", "cart", "ebm", "rf", "xgb", "lgbm", "catboost", "mlp"):
        est = (
            build_tree_estimator(key) if key in ("lgbm", "xgb", "catboost") else build_baseline_estimator(key)
        )
        assert est is not None
    with pytest.raises(FileNotFoundError):
        build_baseline_estimator("unknown_model")
    with pytest.raises(ValueError):
        build_baseline_estimator("lgbm")
    with pytest.raises(ValueError):
        build_tree_estimator("rf")

    y_bin = np.array([0, 0, 1, 1])
    p_bin = np.array([0.1, 0.2, 0.85, 0.95])
    assert 0.2 <= select_youden_threshold(y_bin, p_bin) <= 0.9
    with pytest.raises(ValueError):
        select_youden_threshold(np.array([1, 1]), np.array([0.5, 0.6]))
    assert assign_risk_band(0.75)[0] == "critical"
    assert assign_risk_band(0.55)[0] == "high"
    assert assign_risk_band(0.30)[0] == "moderate"
    assert assign_risk_band(0.10)[0] == "low"

    pipe, card, metrics, d_hash = load_versioned_artifact_dir("heart_failure", "v2.5.0")
    assert card["model_family"] == "CatBoost" and len(d_hash) == 64
    assert "metrics" in metrics
    with pytest.raises(FileNotFoundError):
        load_versioned_artifact_dir("heart_failure", "v0.0.0", root_dir=tmp_path)

    X_toy = np.array([[0.1, 1.0], [0.2, 0.9], [0.8, 0.1], [0.9, 0.2], [0.15, 0.8], [0.85, 0.15]])
    y_toy = np.array([0, 0, 1, 1, 0, 1])
    ebm = fit_labeled_ebm(X_toy, y_toy, ["feat_a", "feat_b"])
    assert hasattr(ebm, "term_names_")
    with pytest.raises(ValueError):
        fit_labeled_ebm(X_toy, y_toy, ["only_one"])

    drop = top_k_attribution_faithfulness(
        lambda arr: arr[:, 0] * 0.8, np.array([1.0, 0.0]), np.array([0.0, 0.0]), np.array([0.8, 0.0]), k=1
    )
    assert drop == pytest.approx(0.8)
    with pytest.raises(ValueError):
        top_k_attribution_faithfulness(
            lambda arr: arr, np.array([1.0]), np.array([1.0, 2.0]), np.array([0.5])
        )

    assert top_k_attribution_concentration(np.array([0.8, 0.2]), k=1) == 0.8
    assert top_k_attribution_concentration(np.array([0.0, 0.0]), k=1) == 0.0
    with pytest.raises(ValueError):
        top_k_attribution_concentration(np.array([0.5]), k=0)

    agr = compute_explainer_agreement(np.array([1.0, 0.3, 0.1]), np.array([0.9, 0.4, 0.05]), top_k=2)
    assert agr["top_k_jaccard"] == 1.0
    with pytest.raises(ValueError):
        compute_explainer_agreement(np.array([1.0]), np.array([1.0, 2.0]))

    assert len(load_evidence_cards()) >= 5
    mc = build_model_card_summary()
    assert "Not a medical device. Not validated for clinical use." in mc["regulatory_status"]
    care = get_ai_care_label("ed_triage", "LightGBM", is_synthetic=True)
    assert care["is_synthetic_cohort"] is True
    fixaih = evaluate_fixaih_checklist()
    assert len(fixaih) == 6 and fixaih[0]["status"] == "VERIFIED"

    cls_m = compute_binary_classification_metrics(y_bin, p_bin)
    assert cls_m["roc_auc"] == 1.0
    with pytest.raises(ValueError):
        compute_binary_classification_metrics(np.array([0, 0]), np.array([0.1, 0.2]))

    X_hf, _ = get_heart_failure_adapter().load_and_prepare()
    lat = measure_cpu_inference_latency_ms(pipe, X_hf.iloc[:5], n_runs=3)
    assert lat["within_budget"] is True
    with pytest.raises(ValueError):
        measure_cpu_inference_latency_ms(pipe, X_hf.iloc[:1], n_runs=0)

    csv_out = export_summary_metrics_csv(out_path=tmp_path / "model_summary.csv")
    assert csv_out.exists()

    fhir = build_fhir_risk_bundle(
        "SIM-CDSS-1", "Female", [{"name": "HF", "prob": 42, "icd10_reference": "I50.9"}]
    )
    assert fhir["resourceType"] == "Bundle"
    with pytest.raises(ValueError):
        build_fhir_risk_bundle("   ", "Male", [])

    icd_map = get_reference_icd10_map()
    assert icd_map["pakistan_heart_failure"] == "I50.9"

    assert load_i18n_bundle("ur")["language"] == "ur"
    with pytest.raises(ValueError):
        load_i18n_bundle("fr")

    vm = build_streamlit_view_model(
        {
            "age": 58,
            "sex": "Male",
            "sys": 136,
            "dia": 84,
            "hr": 82,
            "spo2": 97,
            "creatinine": 1.8,
            "lvef": 35,
            "fbg": 140,
            "hba1c": 8.4,
        },
        lang="en",
    )
    assert vm["safe_fallback_active"] is False and vm["i18n_bundle"]["language"] == "en"


def test_cdss_reexport_wrappers_import_and_execute() -> None:
    """Import and assert all canonical `src/cdss` wrapper submodules cleanly."""
    from cdss.eval.bootstrap import bootstrap_metric_ci
    from cdss.eval.calibration_eval import (
        calibration_curve_bins,
        calibration_slope_intercept,
        expected_calibration_error,
    )
    from cdss.eval.dca import compute_decision_curve
    from cdss.eval.fairness import run_subgroup_bias_audit
    from cdss.eval.robustness import run_gaussian_noise_audit, run_missingness_stress_test
    from cdss.evidence.retriever import OfflineEvidenceRetriever
    from cdss.explain.lime_engine import cross_check_explainers
    from cdss.explain.narrative import project_explanation_by_role
    from cdss.explain.sanity import run_clinical_expectation_audit
    from cdss.explain.shap_engine import compute_global_shap, explain_patient_instance
    from cdss.explain.stability import run_gaussian_noise_audit as explain_noise_audit
    from cdss.explain.surrogate_rules import distill_and_verify_surrogate, explain_instance_surrogate_rule
    from cdss.features.missingness import PLAUSIBILITY_RANGES, MissingnessThresholdFilter
    from cdss.features.pipelines import build_adapter_pipeline, get_transformed_feature_names
    from cdss.features.text_cc import CC_SYNONYM_MAP, ChiefComplaintTextExtractor, normalize_chief_complaint
    from cdss.governance.audit_log import AuditChain
    from cdss.governance.killswitch import KillSwitchController
    from cdss.governance.requirements import compute_er_sr_proxies
    from cdss.governance.roles import project_explanation_by_role as gov_project_role
    from cdss.governance.roles import redact_pii_dict, scan_for_pii_leakage
    from cdss.models.calibration import DIABETES_TRAIN_PREVALENCE, adjust_probability_prior_shift
    from cdss.models.train import run_plug_in_audits, train_all_models
    from cdss.models.tuning import tune_spec_inner_cv

    assert callable(bootstrap_metric_ci) and callable(calibration_curve_bins)
    assert callable(calibration_slope_intercept) and callable(expected_calibration_error)
    assert callable(compute_decision_curve) and callable(run_subgroup_bias_audit)
    assert callable(run_gaussian_noise_audit) and callable(run_missingness_stress_test)
    assert OfflineEvidenceRetriever is not None and callable(cross_check_explainers)
    assert project_explanation_by_role is gov_project_role and callable(run_clinical_expectation_audit)
    assert callable(compute_global_shap) and callable(explain_patient_instance)
    assert callable(explain_noise_audit) and callable(distill_and_verify_surrogate)
    assert callable(explain_instance_surrogate_rule) and "age" in PLAUSIBILITY_RANGES
    assert MissingnessThresholdFilter is not None and callable(build_adapter_pipeline)
    assert callable(get_transformed_feature_names) and "sob" in CC_SYNONYM_MAP
    assert ChiefComplaintTextExtractor is not None and callable(normalize_chief_complaint)
    assert AuditChain is not None and KillSwitchController is not None
    assert callable(compute_er_sr_proxies) and callable(redact_pii_dict) and callable(scan_for_pii_leakage)
    assert adjust_probability_prior_shift(0.5, DIABETES_TRAIN_PREVALENCE, None) == 0.5
    assert callable(run_plug_in_audits) and callable(train_all_models) and callable(tune_spec_inner_cv)
