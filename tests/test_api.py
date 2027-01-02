"""
FastAPI Backend API Integration Tests using TestClient.
"""

from fastapi.testclient import TestClient
import ml_pipeline.cdss_engine as engine
import ml_pipeline.local_store as store
from ml_pipeline.server import app


def _auth_headers(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "CLINICIANS_FILE", tmp_path / "clinicians_store.json")
    store.add_clinician("clinician@test.local", "Test Clinician", "Unit", "test-password-123")
    client = TestClient(app)
    r = client.post("/api/auth/login", json={"id": "clinician@test.local", "password": "test-password-123"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_api_health_models_and_figures(tmp_path, monkeypatch):
    headers = _auth_headers(tmp_path, monkeypatch)
    client = TestClient(app)

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "healthy"

    assert client.get("/api/models-info").status_code == 401
    assert client.get("/api/patients").status_code == 401
    assert client.get("/api/clinicians", headers=headers).status_code == 403

    r_info = client.get("/api/models-info", headers=headers)
    assert r_info.status_code == 200
    body = r_info.json()
    assert body["governance_proxies"]["security_rate_proxy"] == 1.0
    assert "chronic_kidney_disease" in body["benchmarks"]

    r_fig = client.get("/figures/chronic_kidney_disease_calibration_dca.png")
    assert r_fig.status_code == 200


def test_api_predict_and_audit(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "AUDIT_LOG_PATH", str(tmp_path / "api_audit.jsonl"))

    headers = _auth_headers(tmp_path, monkeypatch)
    client = TestClient(app)
    r_pred = client.post("/api/predict", headers=headers, json={
        "id": "SIM-API-01",
        "name": "API Simulation Case",
        "age": 58,
        "sex": "Male",
        "sys": 145,
        "dia": 90,
        "hr": 84,
        "spo2": 97,
        "creatinine": 1.8,
        "lvef": 35,
        "fbg": 154,
        "hba1c": 8.4,
        "viewerRole": "clinician",
        "killSwitchActive": False,
    })
    assert r_pred.status_code == 200
    data = r_pred.json()["data"]
    assert data["safe_fallback_active"] is False
    assert data["primary_disease"] is not None
    assert len(data["evidence_cards"]) > 0

    r_audit = client.get("/api/audit", headers=headers)
    assert r_audit.status_code == 200
    assert r_audit.json()["integrity"]["valid"] is True
    assert r_audit.json()["integrity"]["total_blocks"] == 1
