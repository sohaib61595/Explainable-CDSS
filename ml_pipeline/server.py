"""
CDSS Local Backend API Server (FastAPI + Uvicorn)
Exposes:
  - /api/health
  - /api/predict (real leak-free GBDT inference + TreeSHAP + Surrogate + Evidence + Kill-Switch + SHA-256 Audit)
  - /api/models-info (real executed benchmarks, calibration, DCA, robustness, bias, ER/SR governance JSONs)
  - /api/audit (cryptographic SHA-256 chain ledger & live integrity verification)
  - /figures/* (real generated SHAP Beeswarm & Calibration/DCA PNGs)
  - /* (Static React SPA build)
"""

import hashlib
import json
import os
import secrets
import sys
import time
from typing import Any, Dict, Optional
import yaml
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

if getattr(sys, "frozen", False):
    BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
else:
    BASE_DIR = os.path.dirname(CURRENT_DIR)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import ml_pipeline.cdss_engine as cdss_engine
import ml_pipeline.local_store as local_store
from ml_pipeline.cdss_engine import predict_patient, PIPELINES
from src.adapters.registry import load_all_adapters, get_combined_ui_form_metadata
from src.audit.hash_chain import AuditChain

app = FastAPI(title="Interpretable-CDSS API", version="2.5-RESEARCH")

_cors_origins = [
    o.strip()
    for o in os.environ.get(
        "CDSS_CORS_ORIGINS",
        "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:4173,http://localhost:4173,http://127.0.0.1:8000,http://localhost:8000",
    ).split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def _security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


# --- Session auth (server-side, in-memory; offline single-workstation prototype) ---
SESSION_TTL_SECONDS = int(os.environ.get("CDSS_SESSION_TTL_SECONDS", str(8 * 60 * 60)))
_sessions: Dict[str, Dict[str, Any]] = {}
_login_failures: Dict[str, list] = {}
LOGIN_MAX_FAILURES = 5
LOGIN_WINDOW_SECONDS = 300


def _token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _issue_session(user: Dict[str, Any]) -> str:
    token = secrets.token_urlsafe(32)
    _sessions[_token_digest(token)] = {"user": user, "expires_at": time.time() + SESSION_TTL_SECONDS}
    return token


def require_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    digest = _token_digest(authorization.removeprefix("Bearer ").strip())
    session = _sessions.get(digest)
    if not session or session["expires_at"] < time.time():
        _sessions.pop(digest, None)
        raise HTTPException(status_code=401, detail="Session expired or invalid")
    return session["user"]


def require_admin(user: Dict[str, Any] = Depends(require_user)) -> Dict[str, Any]:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return user

def _resolve_live_or_bundled(rel_path: str) -> str:
    """Prefer live workspace files next to the .exe (so React rebuilds appear instantly), else bundled _MEIPASS."""
    candidates = []
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        candidates.append(os.path.join(exe_dir, rel_path))
        candidates.append(os.path.join(os.path.dirname(exe_dir), rel_path))
    candidates.append(os.path.join(os.getcwd(), rel_path))
    candidates.append(os.path.join(BASE_DIR, rel_path))
    for cand in candidates:
        if os.path.exists(cand):
            return cand
    return os.path.join(BASE_DIR, rel_path)


METRICS_DIR = _resolve_live_or_bundled(os.path.join("reports", "metrics"))
FIGURES_DIR = _resolve_live_or_bundled(os.path.join("reports", "figures"))


class PatientData(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: Optional[str] = None
    name: Optional[str] = None
    nameUrdu: Optional[str] = None
    sex: Optional[str] = None
    age: Optional[float] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    sys: Optional[float] = None
    dia: Optional[float] = None
    hr: Optional[float] = None
    spo2: Optional[float] = None
    rr: Optional[float] = None
    temp: Optional[float] = None
    creatinine: Optional[float] = None
    lvef: Optional[float] = None
    fbg: Optional[float] = None
    hba1c: Optional[float] = None
    uacr: Optional[float] = None
    na: Optional[float] = None
    k: Optional[float] = None
    platelets: Optional[float] = None
    dyspnea: Optional[bool] = None
    edema: Optional[bool] = None
    fatigue: Optional[bool] = None
    polyuria: Optional[bool] = None
    chestTightness: Optional[bool] = None
    smoking: Optional[bool] = None
    viewerRole: Optional[str] = "clinician"
    killSwitchActive: Optional[bool] = False
    expectedDiabetesPrevalence: Optional[float] = 0.6154


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "Interpretable-CDSS"}


def _read_metric_json(filename: str):
    path = os.path.join(METRICS_DIR, filename)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


@app.get("/api/adapters", dependencies=[Depends(require_user)])
def get_adapters_metadata():
    """Returns dynamic plug-in disease adapters, units, valid ranges, and EN/UR form labels (§2.2)."""
    adapters = load_all_adapters(base_dir=BASE_DIR)
    return get_combined_ui_form_metadata(adapters)


@app.get("/api/canonical-schema", dependencies=[Depends(require_user)])
def get_canonical_schema():
    """Returns §3.6 cross-dataset canonical harmonisation vocabulary with verified units/bounds."""
    schema_path = os.path.join(BASE_DIR, "configs", "canonical_schema.yaml")
    if os.path.exists(schema_path):
        with open(schema_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {"concepts": {}}


def _read_rel_json(rel_path: str):
    path = _resolve_live_or_bundled(rel_path)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.get("/api/models-info", dependencies=[Depends(require_user)])
def get_models_info():
    adapters_meta = get_combined_ui_form_metadata(load_all_adapters(base_dir=BASE_DIR))
    return {
        "disjoint_cohorts_disclosure": adapters_meta["disjoint_cohorts_disclosure"],
        "summary": _read_metric_json("all_models_summary.json"),
        "benchmarks": _read_metric_json("model_benchmark_comparison.json"),
        "missingness_audit": _read_metric_json("missingness_audit.json"),
        "missingness_ablation": _read_metric_json("missingness_ablation.json"),
        "correlation_audit": _read_metric_json("correlation_audit.json"),
        "calibration_ablation": _read_metric_json("calibration_ablation.json"),
        "explainer_crosscheck": _read_metric_json("explainer_crosscheck.json"),
        "surrogate_verification": _read_metric_json("surrogate_verification.json"),
        "stress_tests": _read_metric_json("stress_test_results.json"),
        "noise_robustness": _read_metric_json("noise_robustness.json"),
        "subgroup_bias": _read_metric_json("subgroup_bias_audit.json"),
        "governance_proxies": _read_metric_json("governance_proxies.json"),
        "clinical_expectation_audit": _read_metric_json("clinical_expectation_audit.json"),
        "too_good_to_be_true_audit": _read_metric_json("too_good_to_be_true_audit.json"),
        "optuna_tuning_audit": _read_metric_json("optuna_tuning_audit.json"),
        "disease_modules_manifest": _read_metric_json("disease_modules_manifest.json"),
        "section3_ablations": _read_metric_json("section3_ablations.json"),
        "ckd_cleaning_log": _read_metric_json("ckd_cleaning_log.json"),
        "ed_triage_synthetic_audit": _read_metric_json("ed_triage_synthetic_audit.json"),
        "dataset_profiles": _read_metric_json("dataset_profiles.json"),
        "p5_model_selection": _read_metric_json("p5_model_selection.json"),
        "p7_explainability_summary": _read_metric_json("p7_explainability_summary.json"),
        "p8_evidence_eval": _read_metric_json("p8_evidence_eval.json"),
        "p9_governance_audit": _read_metric_json("p9_governance_audit.json"),
        "p10_robustness_summary": _read_metric_json("p10_robustness_summary.json"),
        "p12_hardware_profile": _read_metric_json("p12_hardware_profile.json"),
        "model_cards": _read_rel_json(os.path.join("reports", "governance", "model_cards_v2.5.1.json")),
        "care_labels": _read_rel_json(os.path.join("reports", "governance", "ai_care_labels_v2.5.1.json")),
        "true_overfit_audit": _read_rel_json(os.path.join("reports", "qa", "TRUE_OVERFIT_AUDIT.json")),
        "qa_audit_results": _read_rel_json(os.path.join("reports", "qa", "QA_AUDIT_RESULTS.json")),
        "provenance_caveat": cdss_engine.PROVENANCE_CAVEAT,
    }


@app.get("/api/audit", dependencies=[Depends(require_user)])
def get_audit_chain():
    log_path = cdss_engine.AUDIT_LOG_PATH
    chain = AuditChain(log_path)
    integrity = chain.verify_integrity()
    entries = []
    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s:
                    entries.append(json.loads(s))
    return {
        "integrity": integrity,
        "entries": entries[-50:][::-1],  # newest first, max 50
    }


class ClinicianCreate(BaseModel):
    id: str
    name: str
    unit: Optional[str] = "Primary Care Unit"
    role: Optional[str] = "clinician"
    password: str


class ClinicianLoginRequest(BaseModel):
    id: str
    password: str


@app.get("/api/clinicians", dependencies=[Depends(require_admin)])
def get_clinicians():
    return {"clinicians": local_store.list_clinicians()}


@app.post("/api/clinicians", dependencies=[Depends(require_admin)])
def create_clinician(payload: ClinicianCreate):
    try:
        created = local_store.add_clinician(
            payload.id, payload.name, payload.unit or "Primary Care Unit", payload.password, payload.role or "clinician"
        )
        return {"success": True, "clinician": created}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/clinicians/{clinician_id:path}", dependencies=[Depends(require_admin)])
def delete_clinician(clinician_id: str):
    try:
        res = local_store.remove_clinician(clinician_id)
        return {"success": True, **res}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/auth/login")
@app.post("/api/auth/clinician-login")
def login(payload: ClinicianLoginRequest, request: Request):
    client = request.client.host if request.client else "unknown"
    key = f"{client}:{payload.id.strip().lower()}"
    now = time.time()
    failures = [t for t in _login_failures.get(key, []) if now - t < LOGIN_WINDOW_SECONDS]
    if len(failures) >= LOGIN_MAX_FAILURES:
        raise HTTPException(status_code=429, detail="Too many failed login attempts. Try again later.")
    user = local_store.authenticate_clinician(payload.id, payload.password)
    if not user:
        failures.append(now)
        _login_failures[key] = failures
        raise HTTPException(status_code=401, detail="Invalid ID or password.")
    _login_failures.pop(key, None)
    return {"success": True, "user": user, "token": _issue_session(user), "expires_in": SESSION_TTL_SECONDS}


@app.get("/api/auth/me")
def auth_me(user: Dict[str, Any] = Depends(require_user)):
    return {"success": True, "user": user}


@app.post("/api/auth/logout")
def logout(authorization: Optional[str] = Header(default=None), user: Dict[str, Any] = Depends(require_user)):
    if authorization and authorization.startswith("Bearer "):
        _sessions.pop(_token_digest(authorization.removeprefix("Bearer ").strip()), None)
    return {"success": True}


@app.get("/api/patients", dependencies=[Depends(require_user)])
def get_patients():
    return {"patients": local_store.list_patients()}


@app.get("/api/patients/analytics", dependencies=[Depends(require_user)])
def get_patients_analytics():
    patients = local_store.list_patients()
    return local_store.compute_patient_analytics(patients)


@app.post("/api/patients/batch-evaluate", dependencies=[Depends(require_user)])
def batch_evaluate_patients():
    patients = local_store.list_patients()
    results = []
    disease_totals: dict = {}
    high_risk_count = 0
    for p in patients:
        try:
            pred = predict_patient(dict(p))
            prim = pred.get("primary_disease") or {}
            if not pred.get("safe_fallback_active") and (prim.get("prob") or 0) >= 70:
                high_risk_count += 1
            for d in pred.get("diseases", []):
                did = d.get("id")
                disease_totals.setdefault(did, {"name": d.get("name"), "probs": [], "is_synthetic": bool(d.get("is_synthetic"))})
                disease_totals[did]["probs"].append(d.get("prob", 0))
            results.append({
                "id": p.get("id"),
                "name": p.get("name"),
                "primary_disease": prim.get("name"),
                "primary_prob": prim.get("prob"),
                "safe_fallback_active": bool(pred.get("safe_fallback_active")),
                "diseases": {d["id"]: d["prob"] for d in pred.get("diseases", [])},
            })
        except Exception as exc:
            results.append({"id": p.get("id"), "name": p.get("name"), "error": str(exc)})
    summary = [
        {
            "id": k,
            "name": v["name"],
            "is_synthetic": v["is_synthetic"],
            "mean_prob": round(sum(v["probs"]) / len(v["probs"]), 1) if v["probs"] else 0,
            "high_ge_70": sum(1 for x in v["probs"] if x >= 70),
            "mod_40_69": sum(1 for x in v["probs"] if 40 <= x < 70),
            "low_lt_40": sum(1 for x in v["probs"] if x < 40),
        }
        for k, v in disease_totals.items()
    ]
    return {
        "total_evaluated": len(results),
        "high_risk_patients": high_risk_count,
        "disease_summary": summary,
        "per_patient": results,
    }


@app.post("/api/patients", dependencies=[Depends(require_user)])
def save_patient(patient: PatientData):
    try:
        data = (
            patient.model_dump(exclude_none=True)
            if hasattr(patient, "model_dump")
            else patient.dict(exclude_none=True)
        )
        saved = local_store.upsert_patient(data)
        return {"success": True, "patient": saved}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/patients/{patient_id}", dependencies=[Depends(require_user)])
def delete_patient_endpoint(patient_id: str):
    try:
        res = local_store.delete_patient(patient_id)
        return {"success": True, **res}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/predict", dependencies=[Depends(require_user)])
def predict_endpoint(patient: PatientData):
    try:
        data = (
            patient.model_dump(exclude_none=True)
            if hasattr(patient, "model_dump")
            else patient.dict(exclude_none=True)
        )
        result = predict_patient(data)
        return {
            "success": True,
            "data": result,
        }
    except Exception:
        raise HTTPException(status_code=500, detail="Prediction failed. Check server logs.")


if os.path.exists(FIGURES_DIR):
    app.mount("/figures", StaticFiles(directory=FIGURES_DIR), name="figures")

DIST_DIR = _resolve_live_or_bundled(os.path.join("react_app", "dist"))
if os.path.exists(DIST_DIR):
    app.mount("/", StaticFiles(directory=DIST_DIR, html=True), name="static_react")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
