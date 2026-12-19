# Independent SQA & Clinical ML Audit Report (`reports/qa/QA_AUDIT_REPORT.md`, `v1.2.1`)

> **Date:** 2026-12-19 | **Host:** Windows 11 (`AMD64`, 12 logical CPUs, `7.41` GB RAM, Python `3.13.14`, CPU-only)
> **Scope:** Live model overfitting/underfitting audit, medical metrics comparison, CDSS hallucination & sanity checks, security/PII fuzzing, live interactive Chrome UI testing (Streamlit 9 pages + FastAPI + React SPA), static `.exe` PE check, and full CI check.

---

## 1. Defects Caught & Remediated Live During SQA

| ID | Severity | Defect Found | Root Cause | Fix & Verified Status |
| :--- | :---: | :--- | :--- | :--- |
| **QA-BUG-01** | **CRITICAL** | `email` (`patient@example.pk`) leaked into SHA-256 `CanonicalAuditLedger` JSONL | `src/audit/privacy_aspect.py` `DIRECT_PII_FIELDS` omitted `email`, `mobile`, `passport`, `mrn`, `ssn`, `patient_name`, `full_name` | Added all 9 keys -> **`Audit/PII passed: True`** (`QA_AUDIT_RESULTS.json`) + permanent regression test |
| **QA-BUG-02** | **CRITICAL** | `POST /api/predict {}` silently returned risk scores for a fabricated patient | `ml_pipeline/server.py` `PatientData` defaulted clinical fields to `"Tariq Mahmood"`, `age=58`, `lvef=35`, `hba1c=8.4`, etc. | Set clinical defaults to `None` + `exclude_none=True` -> **`empty_payload_handled_safely: true`** (`safe_fallback_active: true`) + permanent regression test |
| **QA-BUG-03** | **HIGH** | `temp=37.2` (°C entered where °F `[90, 109]` expected) bypassed Compliance Gate & returned 4 risk scores (also caught `temp=36.8` in `test_p11_streamlit_app.py`!) | `src/data/missingness.py` `PLAUSIBILITY_RANGES` had `"temperature"` but missed `"temp"` alias sent by UI/API | Added `"temp": (90.0, 109.0)` -> **`temp_celsius_37: [true, null]`** (blocked) + fixed `test_p11_streamlit_app.py` sample fixture to `98.4°F` + permanent regression test |
| **QA-BUG-04** | **MEDIUM** | Streamlit Urdu RTL did not apply on toggle click, and slider/JSON flipped under RTL | `_render_page_settings` missed `st.rerun()` on language change; BaseWeb slider & JSON assume LTR coordinates | Added `st.rerun()` + `!important` RTL CSS scoping LTR onto `stSlider`/`stJson` -> **`page_i_urdu_rtl_computed: true`** + visual inspection passed |
| **QA-BUG-05** | **MEDIUM** | React SPA hit `ERR_CONNECTION_REFUSED` when served from non-`8000` ports | `react_app/src/services/api.js` checked `port === "8000"` instead of excluding only Vite dev ports `5173`/`4173` | Updated `getApiBase()` + rebuilt `react_app/dist/` -> `ERR_CONNECTION_REFUSED` eliminated (only 1 harmless `/favicon.ico` 404 remains) |
| **QA-BUG-06** | **LOW** | `lr_l1` (`saga` solver) emits `ConvergenceWarning` on `heart_failure`; `sklearn`/`shap` emit feature-name & list-output `UserWarning`s | Non-blocking library warnings (`max_iter`, numpy-array predict on fitted LGBMClassifier) | Logged as non-blocking cleanup backlog |
| **QA-BUG-07** | **LOW** | FastAPI serves `/favicon.ico` as `404` in browser console | Static React `dist/` has no `favicon.ico` | Logged as minor cosmetic polish |

---

## 2. True Out-of-Fold Overfitting / Underfitting & Medical Metrics Audit (`TRUE_OVERFIT_AUDIT.json`)

Reconstructed cleanly inside leak-free **5-fold Stratified / StratifiedGroupKFold CV** (`seed=42`, zero in-sample wrapper fallback) plus **shuffled-label target-leakage sanity check**:

| Cohort (`n`, `prev`) | Model | 1-SE | Train AUC | CV AUC | Gap | Train LL | CV LL (Ratio) | Shuf AUC | BSS | ECE (eq-f) | Cal Slope | Fit Diagnosis |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `heart_failure` (`299`, `0.321`) | `rf` | `*` | `0.9096` | `0.7980` | `+0.1116` | `0.4124` | `0.5098` (`×1.24`) | `0.4679` | `0.232` | `0.0573` | `1.283` | **Small-n Overfit / High Variance** |
| `heart_failure` | `lgbm` | | `0.8880` | `0.7980` | `+0.0901` | `0.4240` | `0.5046` (`×1.19`) | `0.5201` | `0.241` | `0.0486` | `1.167` | **Small-n Overfit / High Variance** |
| `heart_failure` | `lr_l1` | | `0.8118` | `0.7790` | `+0.0328` | `0.4883` | `0.5266` (`×1.08`) | `0.5013` | `0.200` | `0.0291` | `0.993` | **Well-Fitted** (best calibration slope) |
| `diabetes_early` (`520`, `0.615`) | `catboost` | `*` | `1.0000` | `0.9774` | `+0.0225` | `0.0641` | `0.2140` (`×3.34`) | `0.4868` | `0.721` | `0.0155` | `1.063` | **Train-LL Memorization** (GBDT on binary survey) |
| `diabetes_early` | `lgbm` | | `0.9986` | `0.9595` | `+0.0391` | `0.0887` | `0.2636` (`×2.97`) | `0.4863` | `0.670` | `0.0262` | `0.885` | **Train-LL Memorization** |
| `diabetes_early` | `lr_l1` | | `0.9820` | `0.9618` | `+0.0202` | `0.1734` | `0.2459` (`×1.42`) | `0.5114` | `0.667` | `0.0353` | `0.965` | **Mild Overfit Gap** |
| `ckd` (`400`, `0.625`) | `lr_l1` | `*` | `1.0000` | `1.0000` | `+0.0000` | `0.0037` | `0.0157` (`×4.23`) | `0.5450` | `0.982` | `0.0065` | **`9.553`** | **Near-Separable / Label Circularity** (slope blowup!) |
| `ckd` | `lgbm` | | `1.0000` | `0.9996` | `+0.0004` | `0.0031` | `0.0177` (`×5.65`) | `0.5449` | `0.984` | `0.0031` | `1.269` | **Near-Separable / Label Circularity** |
| `ed_triage [SYNTHETIC]` (`4000`) | `xgb` | `*` | `0.9946` | `0.8859` | `+0.1087` | `0.1672` | `0.4196` (`×2.51`) | `0.5108` | `0.455` | `0.0201` | `1.006` | **Overfit on Synthetic Interactions** |
| `ed_triage [SYNTHETIC]` | `lgbm` | | `0.9935` | `0.8832` | `+0.1103` | `0.1745` | `0.4245` (`×2.43`) | `0.5140` | `0.445` | `0.0237` | `0.979` | **Overfit on Synthetic Interactions** |
| `ed_triage [SYNTHETIC]` | `lr_l1` | | `0.8104` | `0.7590` | `+0.0515` | `0.5305` | `0.5887` (`×1.11`) | `0.4963` | `0.194` | `0.0384` | `0.885` | **Mild Overfit Gap** (closer to real `n=207` `0.6621`) |

- **Underfitting:** **None detected** (all 11 models reach `train AUC 0.8104–1.0000`).
- **Target Leakage:** **None detected** (all 11 shuffled-label AUCs collapse to `0.4679–0.5450`).
- **Clinical Utility Takeaway:** Stronger tree regularization (shallower `max_depth`, higher `min_samples_leaf` / `reg_lambda`) is recommended for future retraining of `heart_failure` and `diabetes_early` to shrink train-vs-CV variance; `ckd`'s `lr_l1` calibration slope (`9.553`) is a textbook warning sign of quasi-complete separation caused by label circularity (`sc`/`bu`/`sg`/`al`).

---

## 3. CDSS "Hallucination", Clinical Sanity & Security Audit (`QA_AUDIT_RESULTS.json`)

- **Textbook Archetype Monotonicity (Low-Risk vs High-Risk Patient):** `4 / 4` passed (`pakistan_heart_failure: 8% → 79%`, `early_stage_diabetes: 3% → 63%` at `10%` community prior, `chronic_kidney_disease: 11% → 99%`, `triage_acuity [SYNTHETIC]: 29% → 99%`).
- **Adversarial / Impossible Input Suppression:** `empty_payload`, `creatinine_umol_180`, `temp_celsius_37`, `spo2_150_impossible`, `age_250_impossible`, `negative_bp`, `manual_killswitch`, and `nan_inf_values` -> **ALL `8 / 8` blocked safely (`safe_fallback_active: true`)**. Valid-vitals payload with XSS/SQLi in `id`/`name` ran without `500` crash and redacted PII before audit storage.
- **Narrative Prescription/Fabrication Guard:** **PASSED** (`0` forbidden prescription terms, `0` unpassed biomarkers hallucinated).
- **Evidence KB Citation & Stub Guard:** **PASSED** (`0` cards `>40` words, `0` missing citations, `0` unopened `STUB`/`TODO-VERIFY` cards leaked into default retrieval).
- **Audit Chain & PII Guard:** **PASSED** (after `QA-BUG-01` fix: `0` PII tokens leaked; `valid_before_tamper=True`, `valid_after_tamper=False`).
- **Hardcoded Secrets Scan (`src/`, `ml_pipeline/`, `configs/`):** **`0` hits**.

---

## 4. Live Interactive UI & `.exe` Verification (`LIVE_UI_QA_RESULTS.json`)

- **Streamlit 9-Page App (Live Chrome):** `console_errors: []`, `page_errors: []`, `streamlit_exceptions: []`; verbatim §9 disclaimer, all 4 cohorts, unit-error (`creatinine=180`) kill-switch, LIME/EBM toggle, Patient redaction, Audit Log RBAC denial, What-If `"NOT CAUSAL"`, Evidence `"Pending clinician review"`, ED Triage `SYNTHETIC DATA ONLY` banner & dataframe, Model Cards, Urdu RTL (`direction: rtl`, slider/JSON kept LTR), and manual kill-switch all verified live. *(Note: initial `1.5s` poll on page `(b)` raced once right before render completed; updated `tools/run_live_ui_qa.py` to wait explicitly for `"CV Uncertainty Interval"`.)*
- **FastAPI Backend (`127.0.0.1:8019`):** **ALL `12 / 12` API checks passed** (`health=200`, `adapters=200`, `canonical_schema=200`, `predict=200` with 4 diseases, prior-shift `10% → 92%` vs `61.5% → 99%`, `killswitch`, `unit_error_180`, **`empty_payload_handled_safely=true`**, malformed JSON `4xx`, XSS/SQLi no `500`).
- **React SPA (`127.0.0.1:8019`):** Loaded cleanly (`body_len=2294`, `page_errors: []`, backend connected, `ERR_CONNECTION_REFUSED` fixed; 1 minor `404` for `/favicon.ico`).
- **Desktop `.exe` (`dist/Interpretable-CDSS/Interpretable-CDSS.exe`):** Exists (`78,401,877` bytes), valid PE `MZ` header (`true`). Native WebView2 GUI window launch was **not** spawned during headless QA.
