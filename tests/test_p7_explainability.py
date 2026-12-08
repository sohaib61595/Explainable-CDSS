"""Phase P7 & GATE G5 unit, property, latency, and worked-example tests (`tests/test_p7_explainability.py`)."""

import json
from pathlib import Path

import joblib
import numpy as np
import pytest
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier

from cdss.config import get_dataset_config
from cdss.data.registry import CANONICAL_ALIAS_MAP, load
from cdss.data.schema import FeatureSpec
from cdss.eval.latency import benchmark_p7_end_to_end_latency
from cdss.explain.agreement import compute_tri_explainer_agreement
from cdss.explain.ebm_native import extract_ebm_global_and_local, fit_labeled_ebm
from cdss.explain.faithfulness import evaluate_deletion_insertion_curves, top_k_attribution_faithfulness
from cdss.explain.lime_engine import explain_instance_lime_with_stability
from cdss.explain.narrative import build_three_role_views, generate_bilingual_narrative
from cdss.explain.sanity import evaluate_expectation_concordance
from cdss.explain.shap_engine import (
    aggregate_cluster_shap,
    compute_correlation_clusters,
    compute_treeshap_dual,
    format_local_top_k_table,
)
from cdss.explain.sparsity import compute_sparsity_index_80, summarize_sparsity_distribution
from cdss.explain.stability import evaluate_physiologic_perturbation_stability
from cdss.explain.surrogate_rules import verify_surrogate_rules_p7
from src.audit.privacy_aspect import scan_for_pii_leakage
from src.core.adapter import ClinicalExpectation
from src.data.preprocessing import get_heart_failure_data_and_pipeline, get_transformed_feature_names

BASE_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = BASE_DIR / "reports"


def test_p7_treeshap_dual_additivity_and_correlation_clusters():
    """Verify dual TreeSHAP exact additivity <= 1e-6 and |rho| > 0.80 cluster warnings."""
    pipe = joblib.load(BASE_DIR / "models" / "pakistan_heart_failure_pipeline.joblib")
    clf = pipe.named_steps["classifier"]
    X_raw, _, cols, _ = get_heart_failure_data_and_pipeline(
        str(BASE_DIR / "datasets" / "pakistan_heart_failure.csv"), DummyClassifier()
    )
    X_trans = np.asarray(pipe[:-1].transform(X_raw), dtype=float)
    names = get_transformed_feature_names(pipe, cols)
    _, _, specs = load("heart_failure")

    res = compute_treeshap_dual(
        clf=clf,
        X_eval=X_trans[:30],
        feature_names=names,
        background_data=X_trans[:20],
        feature_specs=specs,
        correlation_threshold=0.80,
    )
    assert res["additivity_max_abs_error"] <= 1e-6
    assert res["interventional_additivity_max_abs_error"] <= 1e-6
    assert res["shap_logodds"].shape == (30, len(names))
    assert res["shap_prob_scaled"].shape == (30, len(names))

    # Construct an explicitly correlated cluster (|rho| > 0.80) and verify grouping + warning emission
    rng = np.random.RandomState(42)
    z = rng.normal(size=80)
    X_corr = np.column_stack([z, z * 1.5 + rng.normal(scale=0.05, size=80), rng.normal(size=80)])
    clusters, fmap = compute_correlation_clusters(X_corr, ["sbp", "map", "age"], threshold=0.80)
    assert [set(c) for c in clusters] == [{"sbp", "map"}]
    assert fmap["sbp"] == 0 and fmap["map"] == 0

    grouped = aggregate_cluster_shap(np.array([0.8, 0.4, -0.2]), ["sbp", "map", "age"], clusters)
    assert grouped[0]["cluster_signed_shap"] == pytest.approx(1.2, abs=1e-4)

    tbl = format_local_top_k_table(
        x_row=np.array([140.0, 105.0, 62.0]),
        logodds_row=np.array([0.8, 0.4, -0.2]),
        prob_delta_row=np.array([0.12, 0.06, -0.03]),
        feature_names=["sbp", "map", "age"],
        unit_map={"sbp": "mmHg", "map": "mmHg", "age": "years"},
        clusters=clusters,
        feat_to_cluster=fmap,
        top_k=3,
    )
    assert len(tbl["correlated_cluster_warnings"]) == 1
    assert "map, sbp" in tbl["correlated_cluster_warnings"][0]


def test_p7_lime_repeat_stability_ebm_and_tri_agreement():
    """Verify fixed-seed determinism for LIME repeats and tri-explainer rank agreement outputs."""
    rng = np.random.RandomState(7)
    X = rng.normal(size=(90, 4))
    y = (X[:, 0] * 2.2 - X[:, 1] * 1.4 > 0.0).astype(int)
    names = ["creatinine", "lvef", "age", "noise"]
    rf = RandomForestClassifier(n_estimators=25, max_depth=4, random_state=7).fit(X, y)

    lime_a = explain_instance_lime_with_stability(
        rf.predict_proba, X, X[0], names, num_samples=300, n_repeats=4, seed=42
    )
    lime_b = explain_instance_lime_with_stability(
        rf.predict_proba, X, X[0], names, num_samples=300, n_repeats=4, seed=42
    )
    assert lime_a == lime_b
    assert lime_a["n_repeats"] == 4
    assert lime_a["mean_weight_std"] >= 0.0

    ebm = fit_labeled_ebm(X, y, names)
    glob_ebm, loc_ebm = extract_ebm_global_and_local(ebm, X[:8], names)
    assert set(glob_ebm.keys()) == set(names)
    assert loc_ebm.shape == (8, 4)

    tri = compute_tri_explainer_agreement(loc_ebm, loc_ebm * 0.9, loc_ebm, top_k=3)
    assert tri["shap_vs_ebm"]["mean_top3_jaccard"] == 1.0
    assert tri["shap_vs_ebm"]["mean_kendall_tau"] == 1.0


def test_p7_clinical_expectation_concordance_preserves_disagreements():
    """Ensure opposite-direction model patterns are explicitly flagged rather than hidden."""
    rng = np.random.RandomState(42)
    X = rng.normal(size=(120, 2))
    # Intentionally make feature 'a' drive risk POSITIVE even though expectation says LOWER means higher risk
    y = (X[:, 0] > 0.0).astype(int)
    from xgboost import XGBClassifier

    clf = XGBClassifier(n_estimators=15, max_depth=2, random_state=42, eval_metric="logloss").fit(X, y)
    res = evaluate_expectation_concordance(
        clf,
        X,
        ["a", "b"],
        [
            ClinicalExpectation(
                feature="a",
                expected_direction="higher_risk_when_lower",
                clinical_rationale="Intentional inversion test",
            ),
            ClinicalExpectation(
                feature="b",
                expected_direction="higher_risk_when_higher",
                clinical_rationale="Secondary check",
            ),
        ],
    )
    assert "a" in res["flagged_for_clinician_review"]
    assert res["concordance_pct"] < 100.0


def test_p7_surrogate_depth_cap_completeness_consistency_and_faithfulness():
    """Verify CART surrogate <= 4 limit, AUROC fidelity, scope note, and faithfulness superiority."""
    rng = np.random.RandomState(11)
    X = rng.normal(size=(140, 4))
    probs = 1.0 / (1.0 + np.exp(-(2.5 * X[:, 0] - 1.8 * X[:, 1])))
    names = ["f0", "f1", "f2", "f3"]

    with pytest.raises(ValueError, match="max_depth <= 4"):
        verify_surrogate_rules_p7(X[:100], probs[:100], X[100:], probs[100:], names, max_depth=5)

    _, rules, verif = verify_surrogate_rules_p7(
        X[:100], probs[:100], X[100:], probs[100:], names, max_depth=4, min_samples_leaf=8
    )
    assert verif["completeness_passed"] is True
    assert verif["consistency_passed"] is True
    assert verif["teacher_fidelity_auroc"] is not None and verif["teacher_fidelity_auroc"] > 0.80
    assert "NOT Petri-net" in verif["verification_scope_note"]
    assert sum(r["eval_coverage_pct"] for r in rules) == pytest.approx(100.0, abs=0.2)

    # Faithfulness: exact true Shapley attribution weights on monotone probability function
    def _mock_prob(arr: np.ndarray) -> np.ndarray:
        p1 = 1.0 / (1.0 + np.exp(-(2.5 * arr[:, 0] - 1.8 * arr[:, 1])))
        return np.column_stack([1.0 - p1, p1])

    sv_true = np.column_stack([2.5 * X[100:, 0], -1.8 * X[100:, 1], np.zeros(40), np.zeros(40)])
    faith = evaluate_deletion_insertion_curves(_mock_prob, X[100:], np.zeros(4), sv_true, n_random_orders=4)
    assert faith["ablation_faithfulness_margin"] > 0.0
    assert faith["shap_beats_random_deletion"] is True
    assert (
        top_k_attribution_faithfulness(
            _mock_prob,
            np.array([2.0, -2.0, 0.0, 0.0]),
            np.zeros(4),
            np.array([5.0, 3.6, 0.0, 0.0]),
            k=2,
        )
        > 0.4
    )


def test_p7_stability_sparsity_bilingual_narratives_and_roles():
    """Verify bounded perturbation stability, 80% Sparsity Index, YAML EN/UR narratives & 3 role views."""
    rng = np.random.RandomState(9)
    X_ref = np.column_stack([rng.uniform(40, 80, size=60), rng.randint(0, 2, size=60)])
    specs = [
        FeatureSpec(
            name="age",
            label_en="Age",
            label_ur="عمر",
            dtype="continuous",
            unit="years",
            valid_min=0.0,
            valid_max=120.0,
        ),
        FeatureSpec(
            name="anaemia",
            label_en="Anaemia",
            label_ur="خون کی کمی",
            dtype="binary",
            unit="bool",
            valid_min=0.0,
            valid_max=1.0,
        ),
    ]
    stab = evaluate_physiologic_perturbation_stability(
        predict_proba_fn=lambda a: np.column_stack(
            [1.0 - np.clip(a[:, 0] / 100.0, 0, 1), np.clip(a[:, 0] / 100.0, 0, 1)]
        ),
        explain_fn=lambda a: np.column_stack([a[:, 0] * 0.05, a[:, 1] * 0.01]),
        X_eval=X_ref[:15],
        X_train_ref=X_ref,
        feature_names=["age", "anaemia"],
        feature_specs=specs,
        noise_frac=0.05,
        binary_flip_prob=0.02,
        n_repeats=4,
        seed=42,
    )
    assert stab["mean_attribution_spearman_rho"] == pytest.approx(1.0, abs=1e-4)
    assert stab["mean_abs_prob_delta"] < 0.05

    assert compute_sparsity_index_80(np.array([0.85, 0.10, 0.05])) == 1
    assert compute_sparsity_index_80(np.array([0.40, 0.40, 0.15, 0.05])) == 2
    dist = summarize_sparsity_distribution(np.array([[0.4, 0.3, 0.2, 0.1], [0.3, 0.3, 0.25, 0.15]]))
    assert dist["n_patients"] == 2

    top_rows = [
        {
            "feature": "serum_creatinine",
            "value": 2.4,
            "unit": "mg/dL",
            "direction": "risk_elevating",
            "log_odds_phi": 0.92,
            "prob_contribution_pct": 18.4,
            "correlated_cluster": None,
        }
    ]
    narr = generate_bilingual_narrative(
        top_rows,
        prob=0.78,
        feature_labels_en={"serum_creatinine": "serum creatinine"},
        feature_labels_ur={"serum_creatinine": "سیرم کریٹینین"},
    )
    assert "serum creatinine" in narr["en"]
    assert "سیرم کریٹینین" in narr["ur"]

    views = build_three_role_views(
        prob=0.78,
        risk_band_key="high",
        risk_band_label="High Risk (>= 0.65)",
        top_k_table=top_rows,
        narrative_bilingual=narr,
        surrogate_rule={"rule_triggered": "IF serum_creatinine > 1.55 THEN RiskClass=1"},
        expectation_concordance_pct=100.0,
        model_version="v2.5.1",
        model_family="CatBoostClassifier",
        config_sha256="abc123",
        data_sha256="def456",
        shap_additivity_error=1e-15,
    )
    assert views["patient"]["show_technical_shap"] is False
    assert views["patient"]["show_numeric_biomarkers"] is False
    assert "creatinine" not in views["patient"]["summary_en"].lower()
    assert views["developer_auditor"]["config_sha256"] == "abc123"
    assert views["developer_auditor"]["shap_additivity_max_abs_err"] <= 1e-6


def test_p7_single_patient_latency_benchmark_structure():
    """Verify P7 CPU latency benchmark measures p50/p95/p99 and hot-path TreeSHAP timing cleanly."""
    pipe = joblib.load(BASE_DIR / "models" / "pakistan_heart_failure_pipeline.joblib")
    X_raw, _, cols, _ = get_heart_failure_data_and_pipeline(
        str(BASE_DIR / "datasets" / "pakistan_heart_failure.csv"), DummyClassifier()
    )
    names = get_transformed_feature_names(pipe, cols)
    res = benchmark_p7_end_to_end_latency(pipe, X_raw.iloc[:20], names, n_patients=40)
    assert res["n_patients_benchmarked"] == 40
    assert res["p50_total_ms"] <= res["p95_total_ms"] <= res["p99_total_ms"]
    assert res["p95_within_budget_50ms"] is True


def test_p7_gate_g5_generated_artifacts_and_12_worked_examples():
    """GATE G5 verification: assert P7 metrics JSON, 12 worked examples & 12 global SHAP PNGs exist cleanly."""
    sum_path = REPORTS_DIR / "metrics" / "p7_explainability_summary.json"
    ex_path = REPORTS_DIR / "metrics" / "p7_worked_examples.json"
    assert sum_path.exists(), f"Missing P7 summary: {sum_path}"
    assert ex_path.exists(), f"Missing GATE G5 examples: {ex_path}"

    summary = json.loads(sum_path.read_text(encoding="utf-8"))
    worked = json.loads(ex_path.read_text(encoding="utf-8"))
    expected_keys = ("heart_failure", "diabetes_early", "ckd", "ed_triage")
    assert set(expected_keys).issubset(summary.keys())
    assert set(expected_keys).issubset(worked.keys())
    assert summary["ed_triage"]["synthetic_cohort"] is True
    assert worked["ed_triage"]["synthetic_cohort"] is True

    total_worked = 0
    for k in expected_keys:
        s = summary[k]
        assert s["treeshap"]["path_dependent_additivity_max_abs_err"] <= 1e-6
        int_tol = 1e-2 if k == "ed_triage" else 1e-6
        assert s["treeshap"]["interventional_additivity_max_abs_err"] <= int_tol
        assert s["lime_20_repeat_stability"]["n_repeats"] == 20
        assert s["surrogate_rule_verification"]["max_depth"] <= 4
        assert s["cpu_latency_1000_patients"]["n_patients_benchmarked"] == 1000

        exs = worked[k]["worked_examples"]
        assert len(exs) == 3, f"GATE G5 requires 3 worked examples per cohort; got {len(exs)} on {k}"
        total_worked += len(exs)
        for ex in exs:
            rv = ex["role_views"]
            assert {"clinician", "patient", "developer_auditor"} == set(rv.keys())
            assert rv["clinician"]["narrative_en"] and rv["clinician"]["narrative_ur"]
            assert rv["clinician"]["clinical_expectation_concordance_pct"] >= 0.0
            assert rv["patient"]["show_technical_shap"] is False
            assert rv["patient"]["show_numeric_biomarkers"] is False
            assert rv["developer_auditor"]["shap_additivity_within_1e6"] is True
            assert scan_for_pii_leakage(rv)["pii_free"] is True

        for suffix in ("shap_bar.png", "shap_beeswarm_p7.png", "shap_dependence.png"):
            img = REPORTS_DIR / "figures" / f"{k}_{suffix}"
            assert img.exists() and img.stat().st_size > 1000, f"Missing/empty plot: {img}"

    assert total_worked == 12
    assert set(CANONICAL_ALIAS_MAP.keys()) == set(expected_keys)
    assert len(get_dataset_config("heart_failure")["clinical_expectations"]) >= 3


def test_p7_runner_smoke_heart_failure_to_tmp(tmp_path: Path):
    """Execute end-to-end `run_p7_explainability_suite` on heart_failure into isolated `tmp_path`."""
    from cdss.explain.p7_runner import run_p7_explainability_suite

    m_dir = tmp_path / "metrics"
    f_dir = tmp_path / "figures"
    out = run_p7_explainability_suite(
        keys=("heart_failure",),
        out_metrics_dir=m_dir,
        out_figures_dir=f_dir,
        lime_repeats=2,
        latency_patients=10,
        seed=42,
    )
    assert (m_dir / "p7_explainability_summary.json").exists()
    assert (m_dir / "p7_worked_examples.json").exists()
    assert len(out["worked_examples"]["heart_failure"]["worked_examples"]) == 3
    for suf in ("shap_bar.png", "shap_beeswarm_p7.png", "shap_dependence.png"):
        assert (f_dir / f"heart_failure_{suf}").exists()
