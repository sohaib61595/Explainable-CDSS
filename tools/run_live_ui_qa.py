"""Live End-to-End Interactive UI QA Suite: Streamlit (9 Pages) + FastAPI + React SPA + .exe Check.

Purpose:
    Drives BOTH live web applications on this PC using headless Chrome via Playwright,
    executes real interactive user flows (intake submission, unit-error kill-switch,
    role-based redaction, LIME/EBM toggle, What-If perturbation, Evidence badges,
    ED Triage Queue, Model Cards, Audit Log RBAC & hash-chain append, Urdu RTL toggle,
    manual kill-switch, and FastAPI adversarial HTTP fuzzing), checks JS console/page
    errors and Streamlit exceptions, and restores any touched audit log file cleanly.
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports" / "qa"
SHOT_DIR = OUT_DIR / "screenshots"
OUT_JSON = OUT_DIR / "LIVE_UI_QA_RESULTS.json"
AUDIT_FILE = ROOT / "reports" / "p11_canonical_audit_chain.jsonl"


def _wait_http_ok(url: str, timeout_s: float = 45.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise TimeoutError(f"Server not ready at {url} within {timeout_s}s")


def _http_post_json(url: str, payload: Any) -> Dict[str, Any]:
    raw = json.dumps(payload).encode("utf-8") if not isinstance(payload, bytes) else payload
    req = urllib.request.Request(
        url,
        data=raw,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {"status": resp.status, "body": json.loads(resp.read().decode("utf-8"))}
    except urllib.error.HTTPError as exc:
        body_txt = exc.read().decode("utf-8", errors="replace")
        return {"status": exc.code, "body": body_txt[:400]}


def _http_get_json(url: str) -> Dict[str, Any]:
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            ct = resp.headers.get("Content-Type", "")
            raw = resp.read().decode("utf-8", errors="replace")
            return {
                "status": resp.status,
                "content_type": ct,
                "body": json.loads(raw) if "json" in ct else raw[:300],
            }
    except urllib.error.HTTPError as exc:
        return {"status": exc.code, "body": exc.read().decode("utf-8", errors="replace")[:300]}


def _test_streamlit_live() -> Dict[str, Any]:
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    backup_audit = AUDIT_FILE.read_bytes() if AUDIT_FILE.exists() else None
    port = 8521
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(ROOT / "src" / "cdss" / "app" / "streamlit_app.py"),
            "--server.port",
            str(port),
            "--server.address",
            "127.0.0.1",
            "--server.headless",
            "true",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    checks: Dict[str, Any] = {}
    console_errors: List[str] = []
    page_errors: List[str] = []
    st_exceptions: List[str] = []

    def _record_exceptions(pg: Any, step: str) -> None:
        cnt = pg.locator("[data-testid='stException']").count()
        if cnt > 0:
            exc_txt = pg.locator("[data-testid='stException']").first.inner_text()[:300]
            st_exceptions.append(f"{step}: {exc_txt}")

    try:
        _wait_http_ok(f"{url}/_stcore/health", timeout_s=45.0)
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            pg = browser.new_page(viewport={"width": 1440, "height": 900})
            pg.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            pg.on("pageerror", lambda err: page_errors.append(str(err)))

            # (a) Home & verbatim §9 disclaimer
            pg.goto(url, wait_until="networkidle", timeout=45000)
            pg.get_by_text("Research Scope, Cohort Provenance").first.wait_for(state="visible", timeout=60000)
            pg.wait_for_timeout(1000)
            body_a = pg.inner_text("body")
            checks["page_a_verbatim_s9_disclaimer"] = (
                "Explanations show how the model reached a score, not why the patient is ill." in body_a
            )
            checks["page_a_all_4_cohorts"] = all(
                k in body_a for k in ("heart_failure", "diabetes_early", "ckd", "ed_triage")
            )
            _record_exceptions(pg, "page_a")
            pg.screenshot(path=str(SHOT_DIR / "qa_st_home_s9.png"), full_page=True)

            # (b) Patient Assessment + Unit-Error Kill-Switch live test
            pg.locator("[data-testid='stSidebar']").get_by_text("(b) Patient Assessment").first.click()
            pg.get_by_text("Shared Patient-Context Intake").first.wait_for(state="visible", timeout=30000)
            pg.get_by_text("CV Uncertainty Interval").first.wait_for(state="visible", timeout=30000)
            body_b = pg.inner_text("body")
            checks["page_b_shows_cv_intervals"] = "CV Uncertainty Interval" in body_b
            checks["page_b_shows_fhir_expander"] = "HL7 FHIR R4 RiskAssessment Export" in body_b
            checks["page_b_under_1000ms_caption"] = "Target < 1,000 ms" in body_b
            _record_exceptions(pg, "page_b_initial")

            # Now inject creatinine=180.0 (umol/L unit error!) and submit form
            cr_input = pg.get_by_label("Serum Creatinine (mg/dL)")
            cr_input.fill("180.0")
            pg.get_by_role("button", name="Run Interpretable Assessment").click()
            pg.wait_for_timeout(2500)
            body_b_err = pg.inner_text("body")
            checks["page_b_unit_error_180_warns_and_blocks"] = (
                "SAFE FALLBACK ACTIVE" in body_b_err and "CV Uncertainty Interval" not in body_b_err
            )
            pg.screenshot(path=str(SHOT_DIR / "qa_st_unit_error_blocked.png"), full_page=True)
            _record_exceptions(pg, "page_b_unit_err")

            # Reset creatinine back to 1.8 for Explanation & What-If checks
            cr_input.fill("1.8")
            pg.get_by_role("button", name="Run Interpretable Assessment").click()
            pg.wait_for_timeout(2000)

            # (c) Explanation + LIME/EBM toggle + Patient redaction
            pg.locator("[data-testid='stSidebar']").get_by_text("(c) Explanation").first.click()
            pg.get_by_text("Explainability Breakdown").first.wait_for(state="visible", timeout=30000)
            pg.wait_for_timeout(1500)
            pg.get_by_text("Show LIME & EBM Cross-Check Comparison").first.click()
            pg.wait_for_timeout(1500)
            body_c = pg.inner_text("body")
            checks["page_c_lime_ebm_table_shown"] = "LIME 20-Rep Mean Weight SD" in body_c
            checks["page_c_urdu_pending_notice"] = "pending native" in body_c.lower()
            _record_exceptions(pg, "page_c_clinician")

            # Switch role to patient inside Explanation page
            pg.locator("[data-testid='stSelectbox']").first.click()
            pg.get_by_role("option", name="patient").click()
            pg.wait_for_timeout(1500)
            body_c_pat = pg.inner_text("body")
            checks["page_c_patient_redacts_dev_fields"] = (
                "Patient View" in body_c_pat
                and "SHAP Impact" not in body_c_pat
                and "Technical Trace" not in body_c_pat
            )
            _record_exceptions(pg, "page_c_patient")

            # (h) Verify Audit Log denies Patient role
            pg.locator("[data-testid='stSidebar']").get_by_text("(h) Audit Log").first.click()
            pg.get_by_text("Cryptographic Hash-Chained Audit Log Viewer").first.wait_for(
                state="visible", timeout=30000
            )
            pg.wait_for_timeout(1000)
            checks["page_h_patient_denied_audit"] = "Access restricted" in pg.inner_text("body")
            _record_exceptions(pg, "page_h_patient")

            # (d) What-If
            pg.locator("[data-testid='stSidebar']").get_by_text("(d) What-If").first.click()
            pg.get_by_text("What-If Sensitivity Explorer").first.wait_for(state="visible", timeout=30000)
            pg.wait_for_timeout(1500)
            body_d = pg.inner_text("body")
            checks["page_d_not_causal_warning"] = "NOT CAUSAL" in body_d.upper()
            _record_exceptions(pg, "page_d")

            # (e) Evidence
            pg.locator("[data-testid='stSidebar']").get_by_text("(e) Evidence").first.click()
            pg.get_by_text("Offline Clinical Evidence Grounding").first.wait_for(
                state="visible", timeout=30000
            )
            pg.wait_for_timeout(1500)
            body_e = pg.inner_text("body")
            checks["page_e_pending_review_badges"] = "pending clinician review" in body_e.lower()
            checks["page_e_body_excerpt"] = body_e[body_e.find("Offline Clinical Evidence Grounding") :][:300]
            _record_exceptions(pg, "page_e")

            # (f) ED Triage Queue
            pg.locator("[data-testid='stSidebar']").get_by_text("(f) ED Triage Queue").first.click()
            pg.get_by_text("Minimum Risk Filter (%)").first.wait_for(state="visible", timeout=30000)
            pg.wait_for_timeout(1500)
            body_f = pg.inner_text("body")
            checks["page_f_synthetic_banner"] = "SYNTHETIC DATA ONLY" in body_f
            checks["page_f_dataframe_mounted"] = pg.locator("[data-testid='stDataFrame']").count() > 0
            _record_exceptions(pg, "page_f")

            # (g) Model Cards & Care Labels
            pg.locator("[data-testid='stSidebar']").get_by_text("(g) Model Cards & Care Labels").first.click()
            pg.get_by_text("Model Cards & One-Page AI Care Labels").first.wait_for(
                state="visible", timeout=30000
            )
            pg.wait_for_timeout(1000)
            body_g = pg.inner_text("body")
            checks["page_g_all_4_cards"] = all(
                x in body_g for x in ("Heart Failure", "Diabetes", "Kidney", "Triage")
            )
            _record_exceptions(pg, "page_g")

            # (i) Settings -> Urdu RTL + Manual Kill-Switch
            pg.locator("[data-testid='stSidebar']").get_by_text("(i) Settings").first.click()
            pg.get_by_text("System Settings, Localization").first.wait_for(state="visible", timeout=30000)
            pg.wait_for_timeout(1000)
            pg.locator("[data-testid='stSelectbox']").first.click()
            pg.get_by_role("option", name="ur").click()
            pg.wait_for_timeout(1500)
            rtl_dir = pg.locator("[data-testid='stAppViewContainer']").evaluate(
                "el => getComputedStyle(el).direction"
            )
            checks["page_i_urdu_rtl_computed"] = rtl_dir == "rtl"
            pg.screenshot(path=str(SHOT_DIR / "qa_st_urdu_rtl.png"), full_page=True)

            # Toggle Manual Kill-Switch ON and check page (b)
            pg.get_by_text("Engage Manual Clinical Safety Kill-Switch").first.click()
            pg.wait_for_timeout(1500)
            pg.locator("[data-testid='stSidebar']").get_by_text("(b) Patient Assessment").first.click()
            pg.get_by_text("Shared Patient-Context Intake").first.wait_for(state="visible", timeout=30000)
            pg.wait_for_timeout(1500)
            body_b_ks = pg.inner_text("body")
            checks["page_i_manual_killswitch_suppresses_b"] = (
                "SAFE FALLBACK ACTIVE" in body_b_ks and "CV Uncertainty Interval" not in body_b_ks
            )
            _record_exceptions(pg, "page_b_manual_ks")

            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        if backup_audit is None and AUDIT_FILE.exists():
            AUDIT_FILE.unlink()
        elif backup_audit is not None:
            AUDIT_FILE.write_bytes(backup_audit)

    return {
        "checks": checks,
        "all_checks_passed": all(v for v in checks.values() if isinstance(v, bool)),
        "console_errors": console_errors,
        "page_errors": page_errors,
        "streamlit_exceptions": st_exceptions,
    }


def _test_fastapi_and_react_live() -> Dict[str, Any]:
    port = 8019
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "ml_pipeline.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    api_checks: Dict[str, Any] = {}
    react_res: Dict[str, Any] = {}
    try:
        _wait_http_ok(f"{url}/api/health", timeout_s=35.0)
        api_checks["health"] = _http_get_json(f"{url}/api/health")["status"]
        api_checks["adapters"] = _http_get_json(f"{url}/api/adapters")["status"]
        api_checks["canonical_schema"] = _http_get_json(f"{url}/api/canonical-schema")["status"]

        sample_ok = {
            "id": "API-QA-1",
            "age": 60,
            "sex": "male",
            "sys": 140,
            "dia": 86,
            "hr": 82,
            "rr": 18,
            "spo2": 96,
            "temp": 98.4,
            "pain": 2,
            "creatinine": 1.6,
            "lvef": 35,
            "na": 136,
            "hb": 11.4,
            "hba1c": 7.8,
            "fbg": 160,
            "alb": 1,
            "bun": 26,
            "platelets": 230,
            "cpk": 180,
            "polyuria": True,
            "polydipsia": True,
            "weight_loss": False,
            "htn": True,
            "dm": True,
            "smoking": False,
            "expectedDiabetesPrevalence": 0.10,
        }
        p_ok = _http_post_json(f"{url}/api/predict", sample_ok)
        p_high_prev = _http_post_json(
            f"{url}/api/predict", {**sample_ok, "expectedDiabetesPrevalence": 0.615}
        )
        p_ks = _http_post_json(f"{url}/api/predict", {**sample_ok, "killSwitchActive": True})
        p_unit = _http_post_json(f"{url}/api/predict", {**sample_ok, "creatinine": 180.0})
        p_empty = _http_post_json(f"{url}/api/predict", {})
        p_bad_json = _http_post_json(f"{url}/api/predict", b"{bad-json")
        p_xss = _http_post_json(
            f"{url}/api/predict",
            {**sample_ok, "id": "'; DROP TABLE x;--", "name": "<script>alert(1)</script>"},
        )

        def _unwrap_data(resp: Dict[str, Any]) -> Dict[str, Any]:
            b = resp.get("body")
            if isinstance(b, dict) and isinstance(b.get("data"), dict):
                return b["data"]
            return b if isinstance(b, dict) else {}

        def _dm_prob(resp: Dict[str, Any]) -> Any:
            d_obj = _unwrap_data(resp)
            for d in d_obj.get("diseases", []):
                if "diab" in str(d.get("id", "")).lower():
                    return d.get("prob")
            return None

        api_checks["predict_ok_status"] = p_ok["status"]
        api_checks["predict_ok_has_diseases"] = len(_unwrap_data(p_ok).get("diseases", [])) == 4
        api_checks["prior_shift_10pct_lt_61pct"] = (
            _dm_prob(p_ok) is not None
            and _dm_prob(p_high_prev) is not None
            and _dm_prob(p_ok) < _dm_prob(p_high_prev)
        )
        api_checks["prior_shift_values"] = {
            "prev_10pct": _dm_prob(p_ok),
            "prev_61_5pct": _dm_prob(p_high_prev),
        }
        api_checks["killswitch_suppresses"] = bool(_unwrap_data(p_ks).get("safe_fallback_active"))
        api_checks["unit_error_180_handled_safely"] = p_unit["status"] == 200 and bool(
            _unwrap_data(p_unit).get("safe_fallback_active")
        )
        api_checks["empty_payload_handled_safely"] = p_empty["status"] in (200, 400, 422) and (
            p_empty["status"] != 200 or bool(_unwrap_data(p_empty).get("safe_fallback_active"))
        )
        api_checks["malformed_json_returns_4xx"] = 400 <= p_bad_json["status"] < 500
        api_checks["xss_sqli_does_not_500"] = p_xss["status"] == 200

        # Live React SPA check via headless Chrome
        console_errors: List[str] = []
        page_errors: List[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            pg = browser.new_page(viewport={"width": 1440, "height": 900})
            pg.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            pg.on("pageerror", lambda err: page_errors.append(str(err)))
            pg.goto(url, wait_until="networkidle", timeout=30000)
            pg.wait_for_timeout(2000)
            body = pg.inner_text("body")
            pg.screenshot(path=str(SHOT_DIR / "qa_react_spa_live.png"), full_page=True)
            react_res = {
                "http_loaded": len(body.strip()) > 50,
                "backend_connected_not_unreachable": "unreachable" not in body.lower(),
                "body_len": len(body),
                "console_errors": console_errors,
                "page_errors": page_errors,
            }
            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    return {"api_checks": api_checks, "react_spa": react_res}


def _check_desktop_exe() -> Dict[str, Any]:
    exe_path = ROOT / "dist" / "Interpretable-CDSS" / "Interpretable-CDSS.exe"
    if not exe_path.exists():
        return {"exists": False}
    header = exe_path.read_bytes()[:2]
    return {
        "exists": True,
        "path": str(exe_path.relative_to(ROOT)),
        "size_bytes": exe_path.stat().st_size,
        "valid_pe_mz_header": header == b"MZ",
        "interactive_gui_launched_in_headless_qa": False,
        "note": "Checked static PE validity; skipped spawning native WebView2 window in headless QA run.",
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    res = {
        "streamlit_live_qa": _test_streamlit_live(),
        "fastapi_and_react_live_qa": _test_fastapi_and_react_live(),
        "desktop_exe_check": _check_desktop_exe(),
    }
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
