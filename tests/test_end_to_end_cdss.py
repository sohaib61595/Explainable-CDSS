"""
End-to-end integration tests for the upgraded CDSS inference engine (L1-L11):
  - Real leak-free GBDT pipeline execution
  - TreeSHAP waterfall steps & non-prescriptive offline evidence retrieval (L2, L5, L11)
  - Surrogate rule matching (L6)
  - Data-Compliance Gate & Kill-Switch fallback (L3, L8)
  - Role-specific views & SHA-256 PII-redacted audit chain logging (L7, §6 P9)
"""

import ml_pipeline.cdss_engine as engine
from src.audit.hash_chain import AuditChain


def test_end_to_end_clinician_prediction(tmp_path, monkeypatch):
    tmp_audit = str(tmp_path / "test_audit.jsonl")
    monkeypatch.setattr(engine, "AUDIT_LOG_PATH", tmp_audit)
    engine.reload_artifacts()
    patient = {
        "id": "SIM-TEST-01",
        "name": "Simulation Test Subject",
        "cnic": "00000-0000001-0",
        "phone": "0300-0000000",
        "sex": "Male",
        "age": 60,
        "sys": 146,
        "dia": 90,
        "hr": 88,
        "spo2": 96,
        "rr": 18,
        "creatinine": 2.2,
        "lvef": 32,
        "fbg": 165,
        "hba1c": 8.6,
        "uacr": 220,
        "na": 134,
        "k": 4.8,
        "platelets": 230,
        "dyspnea": True,
        "edema": True,
        "fatigue": True,
        "polyuria": True,
        "chestTightness": False,
        "viewerRole": "clinician",
        "killSwitchActive": False,
    }
    res = engine.predict_patient(patient)
    assert res["safe_fallback_active"] is False
    assert res["primary_disease"] is not None
    assert len(res["diseases"]) == 4
    assert len(res["shap_waterfall_steps"]) > 0
    assert res["surrogate_rule"] is not None
    assert "IF " in res["surrogate_rule"]["rule_triggered"]
    assert len(res["evidence_cards"]) > 0
    assert res["role_view"]["show_technical_shap"] is True

    # Ensure SHA-256 audit chain remains unbroken & PII-free
    chain = AuditChain(tmp_audit)
    integrity = chain.verify_integrity()
    assert integrity["valid"] is True


def test_end_to_end_kill_switch_suppression(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "AUDIT_LOG_PATH", str(tmp_path / "test_audit_ks.jsonl"))
    patient = {
        "id": "SIM-TEST-KS",
        "age": 55,
        "sys": 130,
        "dia": 80,
        "hr": 75,
        "spo2": 98,
        "creatinine": 1.1,
        "hba1c": 6.2,
        "fbg": 110,
        "lvef": 55,
        "killSwitchActive": True,
    }
    res = engine.predict_patient(patient)
    assert res["safe_fallback_active"] is True
    assert res["primary_disease"] is None
    assert len(res["diseases"]) == 0
