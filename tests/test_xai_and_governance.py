"""
Unit tests covering L2, L3, L4, L5, L6, L7, and L8 clinical CDSS guarantees.
"""

import numpy as np

from src.data.missingness import MissingnessThresholdFilter, check_data_compliance
from src.models.calibration_and_dca import (
    expected_calibration_error,
    calibration_slope_intercept,
    compute_decision_curve,
)
from src.models.surrogate_rules import distill_and_verify_surrogate, explain_instance_surrogate_rule
from src.evidence.retriever import OfflineEvidenceRetriever
from src.audit.privacy_aspect import redact_pii_dict, scan_for_pii_leakage, project_explanation_by_role
from src.audit.kill_switch import KillSwitchController


def test_l3_missingness_filter_leak_free():
    # Col 0 has 10% missing, Col 1 has 50% missing
    X_train = np.array([
        [1.0, np.nan],
        [2.0, 5.0],
        [3.0, np.nan],
        [4.0, 6.0],
        [np.nan, np.nan],
        [6.0, 7.0],
        [7.0, np.nan],
        [8.0, 8.0],
        [9.0, np.nan],
        [10.0, 9.0],
    ])
    filt = MissingnessThresholdFilter(max_missing_fraction=0.25)
    assert not hasattr(filt, "keep_mask_")

    filt.fit(X_train)
    assert list(filt.get_support()) == [True, False]

    # Even if test set has high missingness in Col 0, filter mask remains strictly determined by train fold
    X_val = np.array([[np.nan, 1.0], [2.0, 2.0]])
    out = filt.transform(X_val)
    assert out.shape == (2, 1)


def test_l3_data_compliance_gate():
    ok_res = check_data_compliance({
        "age": 55, "sys": 130, "dia": 82, "hr": 76, "spo2": 98,
        "creatinine": 1.1, "hba1c": 6.0, "fbg": 100, "lvef": 55
    })
    assert ok_res["compliant"] is True
    assert ok_res["status"] == "COMPLIANT"

    # Missing > 50% core fields -> blocked
    bad_miss = check_data_compliance({"age": 55, "sys": 130})
    assert bad_miss["compliant"] is False
    assert bad_miss["status"] == "NON_COMPLIANT_BLOCKED"

    # Implausible biological vital -> blocked
    bad_range = check_data_compliance({
        "age": 220, "sys": 130, "dia": 82, "hr": 76, "spo2": 98,
        "creatinine": 1.1, "hba1c": 6.0, "fbg": 100, "lvef": 55
    })
    assert bad_range["compliant"] is False
    assert len(bad_range["out_of_range"]) == 1


def test_l4_calibration_and_dca_metrics():
    y_true = np.array([0, 0, 0, 0, 0, 1, 1, 1, 1, 1])
    y_prob = np.array([0.1, 0.15, 0.2, 0.1, 0.25, 0.8, 0.85, 0.9, 0.75, 0.95])

    ece = expected_calibration_error(y_true, y_prob, n_bins=5)
    assert 0.0 <= ece < 0.20

    slope_int = calibration_slope_intercept(y_true, y_prob)
    assert slope_int["slope"] > 0.5

    dca = compute_decision_curve(y_true, y_prob, thresholds=[0.20, 0.50, 0.80])
    assert len(dca["curve"]) == 3
    # At 0.5 threshold well-calibrated classifier should beat Treat-None (0.0) and Treat-All
    c_50 = [c for c in dca["curve"] if c["threshold"] == 0.5][0]
    assert c_50["net_benefit_model"] > 0.0


def test_l5_offline_evidence_retriever():
    ret = OfflineEvidenceRetriever()
    ckd_cards = ret.retrieve_for_drivers(
        top_drivers=[{"feature": "sc"}, {"feature": "al"}],
        condition_hint="Chronic Kidney Disease",
        top_k=2,
    )
    assert len(ckd_cards) >= 1
    assert ckd_cards[0]["card_id"].startswith("EV-CKD")
    assert "10.1016/j.kint.2023.10.018" in ckd_cards[0]["identifier"]


def test_l6_surrogate_rule_verification():
    rng = np.random.RandomState(42)
    X_tr = rng.randn(120, 3)
    y_tr = (X_tr[:, 0] > 0.1).astype(int)
    X_ev = rng.randn(60, 3)
    y_ev = (X_ev[:, 0] > 0.1).astype(int)

    surr, rules, ver = distill_and_verify_surrogate(
        X_train=X_tr,
        y_teacher_train=y_tr,
        X_eval=X_ev,
        y_teacher_eval=y_ev,
        feature_names=["sc", "hemo", "age"],
        max_depth=3,
        min_samples_leaf=5,
        seed=42,
    )
    assert ver["formal_verification_status"] == "VERIFIED"
    assert ver["completeness_coverage"] == 1.0
    assert ver["conflicting_rule_pairs"] == 0
    assert ver["multi_match_probe_points"] == 0
    assert ver["teacher_fidelity_accuracy"] >= 0.85

    inst_rule = explain_instance_surrogate_rule(surr, X_ev[0], ["sc", "hemo", "age"])
    assert "IF " in inst_rule["rule_triggered"]
    assert inst_rule["formally_verified"] is True


def test_l7_aspect_privacy_and_roles():
    raw_patient = {
        "name": "Test Case",
        "cnic": "35202-1234567-1",
        "phone": "0300-1234567",
        "age": 55,
        "sys": 140,
        "creatinine": 1.5,
    }
    redacted = redact_pii_dict(raw_patient)
    assert "name" not in redacted
    assert "cnic" not in redacted
    assert "phone" not in redacted
    assert redacted["age"] == 55
    assert scan_for_pii_leakage(redacted)["pii_free"] is True

    dummy_pred = {
        "primary": {"name": "Chronic Kidney Disease", "prob": 72, "ci": [66, 78], "icd10_reference": "N18.9"},
        "shap_risk_drivers": [{"feature": "sc", "value": 1.8}],
        "surrogate_rule": {"rule_triggered": "IF sc > 1.2 THEN Class=1"},
        "data_compliance": {"status": "COMPLIANT"},
    }
    pat_view = project_explanation_by_role(dummy_pred, role="patient")
    assert pat_view["show_technical_shap"] is False
    assert "72 out of 100" in pat_view["natural_frequency"]

    clin_view = project_explanation_by_role(dummy_pred, role="clinician")
    assert clin_view["show_technical_shap"] is True
    assert clin_view["icd10_reference"] == "N18.9"


def test_l8_kill_switch_controller():
    ctrl = KillSwitchController(manual_override=True)
    res = ctrl.evaluate({"age": 55, "sys": 130, "dia": 80, "hr": 75, "spo2": 98, "creatinine": 1.0, "hba1c": 6.0, "fbg": 100, "lvef": 55}, {})
    assert res["safe_fallback_active"] is True
    assert res["ml_inference_allowed"] is False
