"""P12 / GATE G8 QA Pyramid: determinism, metric mutation spot checks, property tests & packaging."""

from __future__ import annotations

import numpy as np
import pytest
import yaml
from hypothesis import given, settings
from hypothesis import strategies as st
from sklearn.metrics import roc_auc_score

from cdss.config import PROJECT_ROOT
from cdss.data.registry import load
from cdss.eval.metrics import (
    compute_binary_classification_metrics,
    compute_comprehensive_predictive_metrics,
)
from cdss.models.calibration import adjust_probability_prior_shift
from cdss.interop.fhir import build_fhir_risk_assessment, validate_fhir_risk_assessment_structure
from cdss.models.p5_trainer import _fit_fold_predict


def test_training_determinism_identical_seed_bitwise_equal() -> None:
    """Running identical-seed fitting twice on Heart Failure yields identical predictions."""
    X_df, y_ser, specs = load("heart_failure")
    feat_cols = [s.name for s in specs if not s.deny_reason and s.name in X_df.columns]
    X = X_df[feat_cols].copy()
    y = np.asarray(y_ser, dtype=int)
    X_tr, y_tr = X.iloc[:220].copy(), y[:220]
    X_te = X.iloc[220:].copy()

    for model_key, params in (
        ("lr_l1", {"C": 0.5}),
        ("lgbm", {"n_estimators": 40, "max_depth": 3, "learning_rate": 0.05, "num_leaves": 7}),
    ):
        p1, _ = _fit_fold_predict(
            dataset_key="heart_failure",
            model_key=model_key,
            best_params=params,
            X_train=X_tr,
            y_train=y_tr,
            X_test=X_te,
            groups_train=None,
            seed=42,
            calibrate=True,
        )
        p2, _ = _fit_fold_predict(
            dataset_key="heart_failure",
            model_key=model_key,
            best_params=params,
            X_train=X_tr,
            y_train=y_tr,
            X_test=X_te,
            groups_train=None,
            seed=42,
            calibrate=True,
        )
        assert np.array_equal(p1, p2), f"Non-deterministic predictions detected for {model_key}"


def test_metric_functions_hand_computed_and_mutation_spot_checks() -> None:
    """Verify exact hand-computed metrics AND confirm inverted/corrupted mutants are caught."""
    y_true = np.array([0, 0, 1, 1], dtype=int)
    y_prob = np.array([0.1, 0.4, 0.6, 0.9], dtype=float)

    # Hand-computed values:
    # ROC-AUC = 1.0, accuracy@0.5 = 1.0, sensitivity = 1.0
    # Brier = ((0.1)^2 + (0.4)^2 + (0.4)^2 + (0.1)^2) / 4 = 0.34 / 4 = 0.085
    m_bin = compute_binary_classification_metrics(y_true, y_prob, threshold=0.5)
    assert m_bin["roc_auc"] == pytest.approx(1.0, abs=1e-4)
    assert m_bin["brier_score"] == pytest.approx(0.085, abs=1e-4)
    assert m_bin["accuracy"] == pytest.approx(1.0, abs=1e-4)
    assert m_bin["sensitivity_recall"] == pytest.approx(1.0, abs=1e-4)

    m_full = compute_comprehensive_predictive_metrics(y_true, y_prob, threshold=0.5, ece_bins=2)
    assert m_full["auprc"] == pytest.approx(1.0, abs=1e-4)
    assert m_full["auprc_baseline"] == pytest.approx(0.5, abs=1e-4)
    assert m_full["brier_score"] == pytest.approx(0.085, abs=1e-4)
    assert m_full["ece_primary_binning"] == "equal_frequency"
    assert m_full["ece"] == m_full["ece_equal_frequency"]
    assert m_full["ece_equal_frequency"] == pytest.approx(0.25, abs=1e-4)
    assert m_full["ece_equal_width"] == pytest.approx(0.25, abs=1e-4)
    assert m_full["operating_point"]["confusion_matrix"]["tp"] == 2
    assert m_full["operating_point"]["confusion_matrix"]["tn"] == 2

    # Mutation-style spot checks: deliberately broken/inverted probabilities MUST fail golden gates
    y_mutant_inverted = 1.0 - y_prob
    mut_auc = roc_auc_score(y_true, y_mutant_inverted)
    mut_full = compute_comprehensive_predictive_metrics(y_true, y_mutant_inverted, threshold=0.5, ece_bins=2)
    assert mut_auc == pytest.approx(0.0, abs=1e-6)
    assert mut_full["brier_score"] > 0.50
    assert mut_full["accuracy"] == pytest.approx(0.0, abs=1e-4)

    y_mutant_constant = np.full_like(y_prob, 0.99)
    mut_const = compute_comprehensive_predictive_metrics(y_true, y_mutant_constant, threshold=0.5, ece_bins=2)
    assert mut_const["roc_auc"] == pytest.approx(0.5, abs=1e-4)
    assert mut_const["brier_score"] > 0.45

    with pytest.raises(ValueError, match="Both"):
        compute_binary_classification_metrics(np.array([1, 1, 1]), np.array([0.2, 0.5, 0.8]))


@settings(max_examples=40, deadline=None)
@given(prob=st.floats(min_value=-50.0, max_value=200.0, allow_nan=False, allow_infinity=False))
def test_property_fhir_probability_always_bounded(prob: float) -> None:
    """Property check: FHIR RiskAssessment clamps any finite probability cleanly into [0, 1]."""
    ra = build_fhir_risk_assessment(
        patient_id="PROP-1",
        diseases=[{"name": "Heart Failure", "prob": prob}],
    )
    p_dec = ra["prediction"][0]["probabilityDecimal"]
    assert 0.0 <= p_dec <= 1.0
    assert validate_fhir_risk_assessment_structure(ra)["valid_structure"] is True


@settings(max_examples=40, deadline=None)
@given(
    p=st.floats(min_value=0.01, max_value=0.99, allow_nan=False, allow_infinity=False),
    pi_target=st.floats(min_value=0.02, max_value=0.50, allow_nan=False, allow_infinity=False),
)
def test_property_prior_shift_identity_and_direction(p: float, pi_target: float) -> None:
    """Property check: prior-shift is identity when target==train and monotone downward when lower."""
    pi_train = 0.615
    same = float(adjust_probability_prior_shift(p, pi_train, pi_train))
    assert same == pytest.approx(p, abs=1e-4)

    shifted = float(adjust_probability_prior_shift(p, pi_train, pi_target))
    assert 0.0 <= shifted <= 1.0
    if pi_target < pi_train:
        assert shifted < p + 1e-6


def test_p12_packaging_citation_dockerfile_and_readme() -> None:
    """Verify CPU-only Dockerfile, README quickstart, and CITATION.cff when docs folder is colocated."""
    cit_path = PROJECT_ROOT / "CITATION.cff"
    if cit_path.exists():
        cit = yaml.safe_load(cit_path.read_text(encoding="utf-8"))
        assert cit["cff-version"] == "1.2.0"
        assert len(cit["references"]) == 4
        licenses = {r.get("license") for r in cit["references"]}
        assert "CC-BY-4.0" in licenses
        assert "ODbL-1.0" in licenses

    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "python:3.11-slim" in dockerfile
    non_comment = "\n".join(ln for ln in dockerfile.splitlines() if not ln.strip().startswith("#")).lower()
    assert "cuda" not in non_comment
    assert "8501" in dockerfile

    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert "RESEARCH PROTOTYPE ONLY" in readme
    makefile_txt = (PROJECT_ROOT / "Makefile").read_text(encoding="utf-8")
    for target in (
        "setup:",
        "data-profile:",
        "data:",
        "train:",
        "evaluate:",
        "explain:",
        "robustness:",
        "app:",
        "test:",
        "test-int:",
        "lint:",
        "typecheck:",
        "check:",
        "docs:",
        "docs-check:",
        "docker-build:",
        "docker-run:",
        "all:",
        "clean:",
    ):
        assert target in makefile_txt, f"Missing Appendix D Make target: {target}"


def test_qa_regressions_pii_temp_and_empty_api_payload(tmp_path, monkeypatch) -> None:
    """Lock in SQA defect fixes: email/mrn PII redaction, temp=37.2°C gate, auth-protected empty POST /api/predict."""
    from fastapi.testclient import TestClient

    import ml_pipeline.local_store as store
    from cdss.governance.audit_log import CanonicalAuditLedger
    from ml_pipeline.server import app
    from src.data.missingness import check_data_compliance

    comp = check_data_compliance({"age": 50, "sys": 120, "dia": 80, "hr": 75, "spo2": 98, "temp": 37.2})
    assert comp["compliant"] is False

    lp = tmp_path / "qa_reg.jsonl"
    led = CanonicalAuditLedger(lp)
    led.append_record(
        role="clinician",
        module="heart_failure",
        model_version="v2.5.1",
        model_hash="h",
        raw_inputs={
            "age": 50,
            "email": "secret@example.pk",
            "mrn": "MRN-999",
            "passport": "AB123456",
        },
        prediction=0.2,
        band="low",
        top_k_drivers=[],
    )
    raw = lp.read_text(encoding="utf-8")
    for tok in ("secret@example.pk", "MRN-999", "AB123456"):
        assert tok not in raw

    monkeypatch.setattr(store, "CLINICIANS_FILE", tmp_path / "clinicians_store.json")
    store.add_clinician("qa@test.local", "QA Tester", "Unit", "qa-password-1234")
    client = TestClient(app)
    assert client.post("/api/predict", json={}).status_code == 401
    tok = client.post("/api/auth/login", json={"id": "qa@test.local", "password": "qa-password-1234"}).json()["token"]
    r_empty = client.post("/api/predict", headers={"Authorization": f"Bearer {tok}"}, json={})
    assert r_empty.status_code == 200
    assert r_empty.json()["data"]["safe_fallback_active"] is True
