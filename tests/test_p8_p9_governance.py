"""Phase P8 (Evidence Grounding), P9 (Governance/Security/Auditability — GATE G6) & Desktop Fix tests."""

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from cdss.evidence.cards import EvidenceCardSpec, load_kb_evidence_cards
from cdss.evidence.evaluator import evaluate_p8_evidence_retrieval
from cdss.evidence.retriever import KBEvidenceRetriever
from cdss.governance.audit_checklist import build_schwarz_inspired_self_audit, evaluate_fixaih_checklist
from cdss.governance.audit_log import CanonicalAuditLedger
from cdss.governance.care_label import generate_per_module_ai_care_labels
from cdss.governance.fault_tree import FAULT_TREE_LEAVES, render_fault_tree_png
from cdss.governance.killswitch import (
    FALLBACK_USER_MESSAGE,
    GovernanceKillSwitch,
    TrainingDistributionGuard,
    compute_file_sha256,
)
from cdss.governance.model_card import generate_per_module_model_cards
from cdss.governance.requirements import (
    GORE_GOAL_MODEL,
    REQUIREMENTS_CATALOG,
    enforce_audit_logging,
    enforce_input_validation_gate,
    enforce_pii_redaction,
    enforce_role_explanation_filter,
)

BASE_DIR = Path(__file__).resolve().parents[1]


def test_p8_kb_yaml_schema_and_pending_review_flags():
    """Verify <=40 word paraphrase enforcement, verified cards, pending badges, and Pakistan stubs."""
    with pytest.raises(ValueError, match="exceeds 40 words"):
        EvidenceCardSpec(
            id="BAD-01",
            topic="Too Long",
            linked_features=["sc"],
            claim_paraphrase=" ".join(["word"] * 41),
            source_title="Test",
            source_org="Org",
            year=2024,
            url_or_doi="https://doi.org/10.1000/test",
            evidence_level="Guideline",
            last_checked="2026-12-08",
        )

    all_cards = load_kb_evidence_cards(include_stubs=True)
    active = [c for c in all_cards if not c.is_stub]
    stubs = [c for c in all_cards if c.is_stub]
    assert len(active) >= 9
    assert {"EV-PK-PCS-STUB", "EV-PK-PES-STUB", "EV-PK-MOH-STUB"}.issubset({s.id for s in stubs})
    for c in all_cards:
        assert c.review_status_label == "pending clinician review"


def test_p8_deterministic_retrieval_synonym_fallback_and_eval():
    """Verify deterministic BM25+TF-IDF top-8 driver retrieval, fallback, and blank supervisor CSV."""
    ret = KBEvidenceRetriever(include_stubs=False)
    drivers = [{"feature": "ejection_fraction"}, {"feature": "serum_creatinine"}, {"feature": "serum_sodium"}]
    res_a = ret.retrieve_for_top_drivers(drivers, condition_hint="heart failure", top_k=2, max_drivers=8)
    res_b = ret.retrieve_for_top_drivers(drivers, condition_hint="heart failure", top_k=2, max_drivers=8)
    assert res_a == res_b
    assert len(res_a) >= 1
    assert res_a[0]["review_status"] == "pending clinician review"
    assert res_a[0]["citation"] and res_a[0]["id"].startswith("EV-HF")

    # Fallback on exact linked_features match when condition hint is blank
    exact = ret.retrieve_for_top_drivers(["polyuria", "polydipsia"], condition_hint="", top_k=2)
    assert any(c["id"] == "EV-DM-01" for c in exact)

    # Check generated P8 artifacts on disk
    ev_json = BASE_DIR / "reports" / "metrics" / "p8_evidence_eval.json"
    spot_csv = BASE_DIR / "reports" / "tables" / "p8_spot_check_table.csv"
    assert ev_json.exists() and spot_csv.exists()
    ev = json.loads(ev_json.read_text(encoding="utf-8"))
    assert ev["deterministic_retrieval_verified"] is True
    assert ev["all_displayed_claims_have_citations"] is True
    assert ev["all_pending_claims_marked_pending_clinician_review"] is True
    with spot_csv.open("r", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 12
    assert all(r["clinician_review_supervisor"] == "" for r in rows)


def test_p9_canonical_audit_ledger_and_tamper_detection(tmp_path: Path):
    """Verify SHA256(prev||canonical_json) ledger records all fields and detects tampering."""
    log_file = tmp_path / "audit.jsonl"
    ledger = CanonicalAuditLedger(log_file)
    e1 = ledger.append_record(
        role="clinician",
        module="heart_failure",
        model_version="v2.5.1",
        model_hash="sha256-hf",
        raw_inputs={"name": "Patient X", "cnic": "35202-000", "age": 65, "serum_creatinine": 2.1},
        prediction=0.74,
        band="Critical Risk",
        top_k_drivers=[{"feature": "ejection_fraction"}, {"feature": "serum_creatinine"}],
    )
    e2 = ledger.append_feedback_override(
        role="clinician",
        module="heart_failure",
        model_version="v2.5.1",
        model_hash="sha256-hf",
        raw_inputs={"name": "Patient X", "age": 65, "serum_creatinine": 2.1},
        prediction=0.74,
        band="Critical Risk",
        top_k_drivers=["ejection_fraction"],
        override_note="Admitted to CCU for IV diuretics.",
    )
    assert "name" not in e1["non_identifying_snapshot"]
    assert "cnic" not in e1["non_identifying_snapshot"]
    assert e1["non_identifying_snapshot"]["age"] == 65
    assert e2["prev_hash"] == e1["record_hash"]
    assert e2["user_override_feedback"] == "Admitted to CCU for IV diuretics."
    assert ledger.verify_chain()["valid"] is True

    # Tamper line 1 prediction silently -> verify_chain() MUST fail
    raw = log_file.read_text(encoding="utf-8")
    log_file.write_text(raw.replace("0.74", "0.12", 1), encoding="utf-8")
    res_bad = ledger.verify_chain()
    assert res_bad["valid"] is False
    assert "tampering detected" in res_bad["error"].lower()


def test_p9_killswitch_ood_hash_and_feature_flags(tmp_path: Path):
    """Verify module disable flag, compliance fail, Mahalanobis/IF OOD fail & SHA-256 mismatch fallback."""
    rng = np.random.RandomState(42)
    X_tr = rng.normal(loc=[55.0, 1.0, 40.0], scale=[10.0, 0.2, 8.0], size=(80, 3))
    guard = TrainingDistributionGuard().fit(X_tr, ["age", "serum_creatinine", "ejection_fraction"])
    assert guard.check_ood(np.array([56.0, 1.05, 42.0]))["in_distribution"] is True
    assert guard.check_ood(np.array([56.0, 250.0, 42.0]))["ood_detected"] is True

    model_file = tmp_path / "dummy.joblib"
    model_file.write_bytes(b"real-model-weights")
    real_sha = compute_file_sha256(model_file)
    ok_rec = {
        "age": 56,
        "sys": 120,
        "dia": 80,
        "hr": 75,
        "spo2": 98,
        "creatinine": 1.0,
        "hba1c": 6.0,
        "fbg": 100,
        "lvef": 45,
    }

    ks = GovernanceKillSwitch()
    pass_res = ks.evaluate_gate(
        module_key="heart_failure",
        patient_record=ok_rec,
        model_path=model_file,
        expected_model_sha256=real_sha,
        ood_guard=guard,
        feature_vector=np.array([56.0, 1.0, 42.0]),
    )
    assert pass_res["ml_inference_allowed"] is True

    # (a) Feature flag disable
    ks.disable_module("heart_failure")
    flag_res = ks.evaluate_gate(module_key="heart_failure", patient_record=ok_rec)
    assert flag_res["safe_fallback_active"] is True
    assert flag_res["user_message"] == FALLBACK_USER_MESSAGE
    ks.enable_module("heart_failure")

    # (b) OOD fail
    ood_res = ks.evaluate_gate(
        module_key="heart_failure",
        patient_record=ok_rec,
        ood_guard=guard,
        feature_vector=np.array([56.0, 300.0, 42.0]),
    )
    assert ood_res["safe_fallback_active"] is True
    assert ood_res["user_message"] == FALLBACK_USER_MESSAGE

    # (c) Integrity hash mismatch
    hash_res = ks.evaluate_gate(
        module_key="heart_failure",
        patient_record=ok_rec,
        model_path=model_file,
        expected_model_sha256="0000badhash",
    )
    assert hash_res["safe_fallback_active"] is True
    assert hash_res["model_integrity_verified"] is False


def test_p9_aspect_decorators_gate_redaction_role_and_audit(tmp_path: Path):
    """Verify cross-cutting aspect decorators filter PII, project roles & log append-only entries."""
    ledger = CanonicalAuditLedger(tmp_path / "aspect_audit.jsonl")

    @enforce_input_validation_gate
    @enforce_pii_redaction
    @enforce_audit_logging(ledger, module_name="ckd", model_version="v2.5.1", model_hash="abc")
    @enforce_role_explanation_filter
    def _run(patient_payload: dict, role: str = "clinician") -> dict:
        assert "name" not in patient_payload
        assert "cnic" not in patient_payload
        return {
            "module": "ckd",
            "prediction": 0.65,
            "band": "High",
            "top_k_drivers": ["sc", "hemo"],
            "primary": {"name": "CKD", "prob": 65, "ci": [60, 70], "icd10_reference": "N18.9"},
            "shap_risk_drivers": [{"feature": "sc", "value": 2.0}],
            "surrogate_rule": {"rule_triggered": "IF sc > 1.2 THEN Class=1"},
        }

    # Blocked incomplete payload never hits function or ledger
    blocked = _run({"age": 50}, role="clinician")
    assert blocked["safe_fallback_active"] is True
    assert blocked["user_message"] == FALLBACK_USER_MESSAGE

    # Valid payload strips PII, projects patient role, and records chain entry
    ok_rec = {
        "name": "Ali",
        "cnic": "35202-1",
        "age": 56,
        "sys": 120,
        "dia": 80,
        "hr": 75,
        "spo2": 98,
        "creatinine": 2.0,
        "hba1c": 6.0,
        "fbg": 100,
        "lvef": 55,
    }
    pat_out = _run(ok_rec, role="patient")
    assert pat_out["show_technical_shap"] is False
    assert pat_out["show_icd10"] is False
    assert ledger.verify_chain()["total_records"] == 1


def test_p9_model_cards_care_labels_checklists_fault_tree_and_proxies(tmp_path: Path):
    """Verify GATE G6 dynamically generated Model Cards, Care Labels, Schwarz/FIXAIH checklists & FTA PNG."""
    assert {"G-TRUST", "G-CONSISTENCY", "G-EVIDENCE", "G-SAFETY", "G-PRIVACY"} == set(GORE_GOAL_MODEL.keys())
    assert len(REQUIREMENTS_CATALOG) == 16

    cards = generate_per_module_model_cards(out_dir=tmp_path)
    labels = generate_per_module_ai_care_labels(out_dir=tmp_path)
    assert set(cards.keys()) == {"heart_failure", "diabetes_early", "ckd", "ed_triage"}
    assert set(labels.keys()) == {"heart_failure", "diabetes_early", "ckd", "ed_triage"}
    assert cards["ed_triage"]["synthetic_cohort"] is False
    assert labels["ed_triage"]["synthetic_cohort"] is False

    schwarz = build_schwarz_inspired_self_audit()
    assert "ADAPTED SELF-ASSESSMENT" in schwarz["adapted_disclaimer"]
    assert schwarz["status_counts"]["Addressed"] >= (8 if (BASE_DIR / "docs").exists() else 7)
    fixaih = evaluate_fixaih_checklist()
    assert len(fixaih) == 6

    png_out = render_fault_tree_png(out_path=tmp_path / "ft.png")
    assert png_out.exists() and png_out.stat().st_size > 5000
    assert len(FAULT_TREE_LEAVES) == 8

    # Assert persisted Gate G6 metrics & Fault Tree PNG exist in workspace reports/
    gov_json = BASE_DIR / "reports" / "metrics" / "p9_governance_audit.json"
    ft_real = BASE_DIR / "reports" / "figures" / "p9_fault_tree.png"
    assert gov_json.exists() and ft_real.exists() and ft_real.stat().st_size > 5000
    gov = json.loads(gov_json.read_text(encoding="utf-8"))
    assert gov["er_sr_project_proxies"]["explainability_rate_proxy"] == 1.0
    assert gov["er_sr_project_proxies"]["security_rate_proxy"] == 1.0


def test_desktop_console_none_uvicorn_config_does_not_crash():
    """Verify frozen console=False null stdout/stderr guard prevents Uvicorn formatter ValueError."""
    import sys
    import uvicorn
    import desktop.main_desktop as md

    orig_out, orig_err = sys.stdout, sys.stderr
    try:
        sys.stdout = None  # type: ignore[assignment]
        sys.stderr = None  # type: ignore[assignment]
        cfg = uvicorn.Config(
            app=md.app, host="127.0.0.1", port=8000, log_level="error", access_log=False, log_config=None
        )
        cfg.load()
        assert cfg.loaded is True
    finally:
        sys.stdout = orig_out
        sys.stderr = orig_err


def test_p8_evaluator_writes_clean_summary_to_tmp(tmp_path: Path):
    """Ensure evaluate_p8_evidence_retrieval writes deterministic JSON and CSV into tmp_path."""
    out = evaluate_p8_evidence_retrieval(
        out_metrics_path=tmp_path / "p8.json",
        out_spot_check_csv=tmp_path / "spot.csv",
    )
    assert out["overall_driver_keyword_concordance_pct"] >= 80.0
    assert (tmp_path / "p8.json").exists() and (tmp_path / "spot.csv").exists()
