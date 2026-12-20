# Changelog

## [1.4.0] - 2026-12-20 (Streamlined Sidebar, Direct Add Patient, Verified AUC-ROC Pills & Lean `.exe`)
- **Sidebar Cleanup & Direct Patient Actions (`Sidebar.jsx`, `App.jsx`):**
  - Added primary **`Add New Patient`** button at the top of `CLINICAL WORKFLOW` (switches directly to the directory and opens the registration modal from any tab).
  - Renamed directory tab clearly to **`All Patients Directory`**.
  - Simplified `MODEL & SAFETY` from 4 tabs down to **2 high-signal tabs**: **`Model & Care Label`** (kept verbatim §9 Mandatory Disclaimer + *"DO NOT RELY ON THIS TOOL AS A MEDICAL PROFESSIONAL"* alert, datasets/provenance, AI Care Labels) and **`Metrics & Governance`** (combined OOF overfit/underfit + AUC-ROC + robustness + P7 latency + Appendix C formulas + `ER`/`SR` proxies + adapted Schwarz `9/11` + live SHA-256 Audit Chain). Deleted unused `GovernanceMetrics.jsx` and `UsageGuideAndNotice.jsx`.
- **Verified AUC-ROC Badges Across UI (`AllDiseasesOverview.jsx`, `PrimaryRiskSummary.jsx`, `DatasetsAndModels.jsx`):** Live values from `/api/models-info` (`p5_model_selection` + `true_overfit_audit`), clearly distinguishing the **deployed live scorer's** nested-CV AUC-ROC (`ckd` `lgbm`: `0.9991`, `diabetes_early` `xgb`: `0.9638`, `heart_failure` `catboost`: `0.7997`, `ed_triage [SYNTHETIC]` `lgbm`: `0.8870`) from the **P5 1-SE benchmark winner** (`ckd` `lr_l1`: `1.0000`, `diabetes_early` `catboost`: `0.9708`, `heart_failure` `rf`: `0.7973`, `ed_triage [SYNTHETIC]` `xgb`: `0.8913`) and 5-fold QA CV AUCs.
- **Leaner Single-File `.exe` & Runtime Fixes (`Interpretable-CDSS.spec`, `src/models/explain.py`, `src/core/model_spec.py`, `desktop/main_desktop.py`):**
  - Moved `matplotlib` (in `explain.py`) and `optuna` (in `model_spec.py`) to lazy imports so neither gets bundled at startup; excluded 15+ unused heavy libraries (`pyarrow`, `plotly`, `matplotlib`, `streamlit`, `interpret`, `optuna`, `faker`, `langchain`, `openai`, `sympy`, `sqlalchemy`, `shapely`, `psycopg2`, `lxml`, etc.) and prevented `xgboost.dll` duplication inside `datas`.
  - Kept `lightgbm`, `xgboost`, `catboost` (all three used by live `models/*.joblib`) and `numba`/`llvmlite` (unconditionally imported by `shap.utils._clustering`).
  - Wrapped `from ml_pipeline.server import app` in `desktop/main_desktop.py` to log startup tracebacks to `desktop_backend_error.log` beside `sys.executable`.
  - **Measured size reduction:** `447,897,428` bytes (`427.1 MiB`, `v1.3.1`) → **`347,606,707` bytes (`331.5 MiB`, `v1.4.0`, `-95.6 MiB`)**. Remaining unpacked core (`737.2 MiB`): `_catboost.pyd` (`321.27 MiB`), `xgboost.dll` (`136.94 MiB`), `llvmlite.dll` (`84.52 MiB`), OpenBLAS DLLs (`38.77 MiB`). **Pentium 4 / 32-bit compatibility:** **No** (64-bit x86_64 Windows 10/11 + WebView2 + modern SIMD wheels).
- **Verified Live:**
  - Headless Chrome UI audit (`reports/qa/LIVE_UI_V140_RESULTS.json` + screenshots `reports/qa/screenshots/v140_*.png`): `0` console errors, `0` page errors, `0` failed requests; visually inspected all 4 updated views (`Model & Care Label`, `Metrics & Governance`, `Risk & XAI`, `All Diseases`) + cross-tab `Add New Patient` modal.
  - Standalone `Interpretable-CDSS.exe` smoke test: cold boot to `/api/health` in **`33.68 s`**, serves `index-Dal-OV5-.js`, `/api/models-info` complete, `/api/audit` valid, live `POST /api/predict` scored all 4 models (`early_stage_diabetes` XGBoost `99%`, `pakistan_heart_failure` CatBoost `31%`, `chronic_kidney_disease` LightGBM `100%`, `triage_acuity` LightGBM `47%`), `10` TreeSHAP steps, `3` evidence cards, `error_log_exists: false`.

## [1.3.1] - 2026-12-19 (Root Single-File `.exe` + Live `react_app/dist/` Resolution)
- **Live-First Asset Loading (`ml_pipeline/server.py`):** Added `_resolve_live_or_bundled()` so `Interpretable-CDSS.exe` loads live `react_app/dist/`, `reports/metrics/`, `reports/figures/`, `reports/governance/`, and `reports/qa/` next to the `.exe` (or repo root) first — meaning any `npm run build` displays **instantly** on the next launch without waiting for PyInstaller — while falling back to the internal `_MEIPASS` bundle for standalone distribution.
- **Single-File Root Launcher (`Interpretable-CDSS.spec`, `Makefile`, `.gitignore`):** Switched PyInstaller from `--onedir` (`dist/Interpretable-CDSS/`) to a single-file `--onefile` binary placed directly at the project root (`Interpretable-CDSS.exe`, mirrored in `dist/Interpretable-CDSS.exe`, excluded from git via `/*.exe`). Added `reports/governance` and `reports/qa` to bundled `datas` so all 4 new `v1.3.0` sidebar tabs work offline even when moved away from the repo.
- **Frozen Error Logging (`desktop/main_desktop.py`):** Writes `desktop_backend_error.log` beside `sys.executable` instead of ephemeral `_MEIPASS`.

## [1.3.0] - 2026-12-19 (Replaced React Sidebar Info Tabs With Real Metrics, Governance, Datasets & Usage Notice)
- **Replaced 4 old React sidebar components** (`AboutModel.jsx`, `ClinicalGuidelines.jsx`, `PatientCounselling.jsx`, `AuditHistory.jsx` removed cleanly) under `GOVERNANCE, EVIDENCE & SAFETY` while preserving the exact layout:
  1. `EvaluationMetrics.jsx` (`Evaluation Metrics`) — live `/api/models-info` table of all 11 OOF Train vs. CV overfit/underfit rows (`TRUE_OVERFIT_AUDIT.json`), shuffled-label leakage check, unit-error gate (`6/6`), MCAR 50% fallback (`46.25%`), Diabetes prior-shift recalibration, P7 1,000-patient CPU latency, and Appendix C metric formulas.
  2. `GovernanceMetrics.jsx` (`Governance & Audit`) — live P9/legacy `ER` & `SR` proxies, adapted Schwarz (2025) 3-family checklist (`9/11`), FIXAIH 6 guidelines, EU AI Act / FDA CDS / DRAP regulatory summaries, and live redacted SHA-256 Audit Chain entries (`entry_id`, `timestamp_utc`, `model_id`, `current_hash`).
  3. `DatasetsAndModels.jsx` (`Datasets & Models`) — provenance caveat banner, all 5 cohorts (`heart_failure`, `diabetes_early`, `ckd`, `ed_triage [SYNTHETIC]`, `mimic_demo`), licenses, SHA-256 prefixes, known traps, 1-SE winners, live AI Care Labels, and CPU-only runtime profile.
  4. `UsageGuideAndNotice.jsx` (`Usage Guide & Notice`) — verbatim §9 Mandatory Disclaimer + bold **"DO NOT rely on this tool as a medical professional"** notice, 5-step prescribed safe-use protocol, Do's/Don'ts grid, and referenced offline guidelines tagged `Pending clinician review`.
- **Backend API (`ml_pipeline/server.py`):** Enriched `/api/models-info` with `dataset_profiles`, `p5_model_selection`, `p7_explainability_summary`, `p8_evidence_eval`, `p9_governance_audit`, `p10_robustness_summary`, `p12_hardware_profile`, `model_cards`, `care_labels`, `true_overfit_audit`, and `qa_audit_results`; added `204` `/favicon.ico` route eliminating browser `404` console error.
- **Verified Live (`react_app/dist/` rebuilt in `5.07s`):** All 4 tabs passed headless Chrome Playwright checks with `0` console errors and `0` page errors; screenshots saved in `reports/qa/screenshots/qa_react_tab_*.png`. *(Note: rebuild `Interpretable-CDSS.exe` via `make exe` to embed the updated SPA and `server.py` fixes into the standalone Windows binary.)*

## [1.2.2] - 2026-12-19 (Complete Test & Verification Results Log)
Recorded verbatim test results across all SQA, model-fit, hallucination, security, live UI, and CI verification suites (raw artifacts in `reports/qa/`):

### 1. Automated CI, Static Checks & Pytest Pyramid
- **`ruff check src tests ml_pipeline scripts tools desktop`:** `All checks passed!` (`d27f162` / `v1.2.1`).
- **`black --check`:** `92 files would be left unchanged.`
- **`mypy src desktop --ignore-missing-imports`:** `Success: no issues found in 114 source files`.
- **`python scripts/make_pipeline.py check` (84 tests, `task-3054`):** `82 passed, 2 failed, 43 warnings in 351.25s (0:05:51)`, `src/cdss` coverage **`86.74%`** (`>= 85%` gate passed). Both failures were caused by the old `temp: 36.8` (°C) test fixture in `tests/test_p11_streamlit_app.py`, newly caught by the `QA-BUG-03` `"temp": (90.0, 109.0)` fix.
- **Re-run after fixture fix (`temp: 98.4°F`):** `pytest tests/test_p11_streamlit_app.py -v` → **`8 passed, 35 warnings in 23.43s`**; `python scripts/make_pipeline.py check-only` → **`docs-check freshness PASSED.`**, **`DOCS CHECK PASSED CLEANLY.`**, `Governance ER Proxy: 0.9659 | SR Proxy: 1.0`, **`ALL CHECKS PASSED CLEANLY.`**
- **Targeted Historical Suite Runs:**
  - `tests/test_p10_robustness.py` → `4 passed in 8.23s`.
  - `tests/test_p11_streamlit_app.py` (pre-fixture-update & post-fix) → `8 passed in 9.47s` / `8 passed in 23.43s`.
  - `tests/test_p12_qa_and_determinism.py` → `5 passed in 10.60s` (later expanded with `test_qa_regressions_pii_temp_and_empty_api_payload`).
  - `v1.2.0` batch (`test_cdss_package`, `test_p12_qa_and_determinism`, `test_xai_and_governance`, `test_adapters_and_audits`, `test_p4_to_p6_gates`) → `38 passed, 9 warnings in 184.02s`.
  - `v1.0.0` full run (`fe17bcb`) → `83 passed, 57 warnings in 339.48s`, coverage `86.88%`.

### 2. True Out-of-Fold Model Fit, Overfitting/Underfitting & Leakage Tests (`reports/qa/TRUE_OVERFIT_AUDIT.json`)
5-fold Stratified / StratifiedGroupKFold CV (`seed=42`) + shuffled-label leakage check:
- `heart_failure` `rf` *(1-SE)*: Train AUC `0.9096` | CV AUC `0.7980` (`+0.1116` gap) | Train LL `0.4124` → CV LL `0.5098` (`×1.24`) | Shuf AUC `0.4679` | BSS `0.232` | `ECE_ef` `0.0573` | Slope `1.283` → **Small-n overfit / high variance**.
- `heart_failure` `lgbm`: Train AUC `0.8880` | CV AUC `0.7980` (`+0.0901` gap) | Train LL `0.4240` → CV LL `0.5046` (`×1.19`) | Shuf AUC `0.5201` | BSS `0.241` | `ECE_ef` `0.0486` | Slope `1.167` → **Small-n overfit / high variance**.
- `heart_failure` `lr_l1`: Train AUC `0.8118` | CV AUC `0.7790` (`+0.0328` gap) | Train LL `0.4883` → CV LL `0.5266` (`×1.08`) | Shuf AUC `0.5013` | BSS `0.200` | `ECE_ef` `0.0291` | Slope `0.993` → **Well-fitted** *(saga `ConvergenceWarning`)*.
- `diabetes_early` `catboost` *(1-SE)*: Train AUC `1.0000` | CV AUC `0.9774` (`+0.0225` gap) | Train LL `0.0641` → CV LL `0.2140` (`×3.34`) | Shuf AUC `0.4868` | BSS `0.721` | `ECE_ef` `0.0155` | Slope `1.063` → **Train-LL memorization**.
- `diabetes_early` `lgbm`: Train AUC `0.9986` | CV AUC `0.9595` (`+0.0391` gap) | Train LL `0.0887` → CV LL `0.2636` (`×2.97`) | Shuf AUC `0.4863` | BSS `0.670` | `ECE_ef` `0.0262` | Slope `0.885` → **Train-LL memorization**.
- `diabetes_early` `lr_l1`: Train AUC `0.9820` | CV AUC `0.9618` (`+0.0202` gap) | Train LL `0.1734` → CV LL `0.2459` (`×1.42`) | Shuf AUC `0.5114` | BSS `0.667` | `ECE_ef` `0.0353` | Slope `0.965` → **Mild overfit gap**.
- `ckd` `lr_l1` *(1-SE)*: Train AUC `1.0000` | CV AUC `1.0000` (`+0.0000` gap) | Train LL `0.0037` → CV LL `0.0157` (`×4.23`) | Shuf AUC `0.5450` | BSS `0.982` | `ECE_ef` `0.0065` | Slope **`9.553`** → **Near-separable / label circularity**.
- `ckd` `lgbm`: Train AUC `1.0000` | CV AUC `0.9996` (`+0.0004` gap) | Train LL `0.0031` → CV LL `0.0177` (`×5.65`) | Shuf AUC `0.5449` | BSS `0.984` | `ECE_ef` `0.0031` | Slope `1.269` → **Near-separable / label circularity**.
- `ed_triage [SYNTHETIC]` `xgb` *(1-SE)*: Train AUC `0.9946` | CV AUC `0.8859` (`+0.1087` gap) | Train LL `0.1672` → CV LL `0.4196` (`×2.51`) | Shuf AUC `0.5108` | BSS `0.455` | `ECE_ef` `0.0201` | Slope `1.006` → **Overfit on synthetic**.
- `ed_triage [SYNTHETIC]` `lgbm`: Train AUC `0.9935` | CV AUC `0.8832` (`+0.1103` gap) | Train LL `0.1745` → CV LL `0.4245` (`×2.43`) | Shuf AUC `0.5140` | BSS `0.445` | `ECE_ef` `0.0237` | Slope `0.979` → **Overfit on synthetic**.
- `ed_triage [SYNTHETIC]` `lr_l1`: Train AUC `0.8104` | CV AUC `0.7590` (`+0.0515` gap) | Train LL `0.5305` → CV LL `0.5887` (`×1.11`) | Shuf AUC `0.4963` | BSS `0.194` | `ECE_ef` `0.0384` | Slope `0.885` → **Mild overfit gap**.
- **Summary:** Underfitting: `0 / 11`. Target leakage: `0 / 11` (all shuffled-label AUCs `0.4679–0.5450`).

### 3. Hallucination, Sanity, Evidence & Security Tests (`reports/qa/QA_AUDIT_RESULTS.json`)
- **Archetype Monotonicity (`4 / 4` PASS):** `pakistan_heart_failure` `8% → 79%`, `early_stage_diabetes` (@ `10%` community prior) `3% → 63%`, `chronic_kidney_disease` `11% → 99%`, `triage_acuity [SYNTHETIC]` `29% → 99%`.
- **Adversarial / Unit-Error Suppression (`8 / 8` blocked safely):** `empty_payload`, `creatinine_umol_180`, `temp_celsius_37` *(failed initially, fixed in `QA-BUG-03`)*, `spo2_150_impossible`, `age_250_impossible`, `negative_bp`, `manual_killswitch`, `nan_inf_values`. Valid-vitals XSS/SQLi payload ran without `500` crash.
- **Narrative Prescription/Fabrication Guard:** PASS (`0` forbidden Rx terms, `0` unpassed biomarkers).
- **Evidence KB Integrity & Stub Guard:** PASS (`0` cards `> 40` words, `0` missing citations, `0` stub leaks into default retrieval).
- **Audit Chain & PII Guard:** Initial run FAIL (`email` `patient@example.pk` leaked); post-fix `QA-BUG-01` → **PASS** (`0` PII tokens, `valid_before_tamper=True`, `valid_after_tamper=False`).
- **Hardcoded Secrets Scan (`src/`, `ml_pipeline/`, `configs/`):** PASS (`0` hits).

### 4. Live Browser UI, API & `.exe` Tests (`reports/qa/LIVE_UI_QA_RESULTS.json`)
- **Streamlit 9-Page App (Live Chrome):** `console_errors: []`, `page_errors: []`, `streamlit_exceptions: []`. Verified live: verbatim §9 disclaimer, all 4 cohorts, `<1,000 ms` caption, `creatinine=180` kill-switch fallback, LIME/EBM toggle, Urdu pending notice, Patient redaction, Audit Log RBAC denial, What-If `"NOT CAUSAL"`, Evidence `"Pending clinician review"`, ED Triage `SYNTHETIC DATA ONLY` banner & dataframe, Model Cards, Urdu RTL (`direction: rtl` with slider/JSON kept LTR, `qa_st_urdu_rtl.png`), manual kill-switch suppression. *(One timing-sensitive assertion `page_b_shows_fhir_expander` returned `false` on the last script run while mounting; passed earlier and in `test_p11_streamlit_app.py`.)*
- **FastAPI Live (`127.0.0.1:8019`):** `12 / 12` PASS (`health=200`, `adapters=200`, `canonical_schema=200`, `predict=200` w/ 4 diseases, prior-shift `10% → 92` vs `61.5% → 99`, `killswitch`, `unit_error_180`, `empty_payload_handled_safely: true` *(fixed in `QA-BUG-02`)*, malformed JSON `4xx`, XSS/SQLi no `500`).
- **React SPA (`127.0.0.1:8019`):** Loaded (`body_len=2294`, `page_errors: []`, backend connected, `ERR_CONNECTION_REFUSED` fixed in `QA-BUG-05`; `1` harmless `/favicon.ico` `404`).
- **Windows `.exe`:** `dist/Interpretable-CDSS/Interpretable-CDSS.exe` (`78,401,877` bytes, valid PE `MZ` header; native GUI window not launched in headless QA; rebuild with `make exe` to embed `QA-BUG-02` / `QA-BUG-05` fixes).

### 5. Build Artifacts & Open Environment Notes
- `docs/CDSS_Project_Documentation.{docx,pdf}` rebuilt cleanly via `tools/build_docx.py` (`ms_word_com` PDF fallback; `docker`, `libreoffice`, `pandoc` absent on host).

## [1.2.1] - 2026-12-19 (Deep SQA Defect Remediation & Overfit/UI Audit)
- **CRITICAL Fix (`src/audit/privacy_aspect.py`):** Added missing direct PII keys (`email`, `email_address`, `emailaddress`, `mobile`, `passport`, `mrn`, `ssn`, `patient_name`, `full_name`) to `DIRECT_PII_FIELDS` after live QA caught `email` leaking into SHA-256 audit JSONL snapshots.
- **CRITICAL Fix (`ml_pipeline/server.py`):** Removed silent fabricated adult patient defaults (`"Tariq Mahmood"`, `age=58`, `lvef=35`, `hba1c=8.4`, etc.) from `PatientData` and used `exclude_none=True` so empty `POST /api/predict {}` now activates `safe_fallback_active: true` instead of returning a risk score.
- **HIGH Fix (`src/data/missingness.py`):** Added `"temp": (90.0, 109.0)` alias to `PLAUSIBILITY_RANGES` so Celsius inputs (`temp=37.2`) trigger the Compliance Gate & Kill-Switch across UI/API payloads.
- **MEDIUM UI Fixes (`src/cdss/app/streamlit_app.py`, `react_app/src/services/api.js`):** Added immediate `st.rerun()` on language change + `!important` RTL CSS scoping LTR back onto `stSlider`/`stJson`; fixed `getApiBase()` to use same-origin outside Vite dev ports (`5173`/`4173`) and rebuilt `react_app/dist/`.
- Added permanent QA regression test `test_qa_regressions_pii_temp_and_empty_api_payload` in `tests/test_p12_qa_and_determinism.py`, plus full live QA reports in `reports/qa/`.

## [1.2.0] - 2026-12-19 (Appendices A–D Alignment)
- **Appendix A (`configs/global.yaml`):** Added `ece_primary_binning: equal_frequency`, `ece_secondary_binning: equal_width`, `thresholds`, `explain`, and `latency_budget_ms` blocks while updating `disclaimer` to the exact verbatim §9 text.
- **Appendix C (`ECE` Equal-Frequency + Equal-Width):** Added `expected_calibration_error_equal_frequency()` (`src/models/calibration_and_dca.py`) and updated `compute_comprehensive_predictive_metrics()` (`src/cdss/eval/metrics.py`) to report `ece` (`equal_frequency` primary), `ece_equal_frequency`, and `ece_equal_width` with hand-computed verification.
- **Appendix D (`Makefile`):** Added missing minimum targets `data-profile`, `robustness`, `lint`, and `typecheck`, covering all 19 required targets (`setup`, `data-profile`, `data`, `train`, `evaluate`, `explain`, `robustness`, `app`, `test`, `test-int`, `lint`, `typecheck`, `check`, `docs`, `docs-check`, `docker-build`, `docker-run`, `all`, `clean`).

## [1.1.1] - 2026-12-19 (Verbatim §9 Mandatory Disclaimer Audit Patch)
- Replaced paraphrased disclaimers with the **exact verbatim §9 Mandatory Disclaimer** across all required surfaces: every Streamlit UI page (`src/cdss/app/i18n/en.yaml`), HL7 FHIR R4 `RiskAssessment` note & extension (`src/cdss/interop/fhir.py`), Model Cards (`src/cdss/governance/model_card.py`), AI Care Labels (`src/cdss/governance/care_label.py`), regenerated `reports/governance/*.{json,md}`, `docs/source/09_regulatory_disclaimer.md`, and the Word/PDF title page (`tools/build_docx.py`).
- Bumped `docs/VERSION` (`1.1.0 → 1.1.1`), synchronized `tests/test_cdss_package.py`, verified `docs-check` freshness, and added verbatim §9 assertion check in `tests/test_p11_streamlit_app.py`.

## [1.1.0] - 2026-12-19 (Living Documentation Protocol Upgrade, §7)
- Added `docs/templates/module_doc_template.md`, `tools/export_run_records.py` (`42` canonical §7.5 JSON experiment records in `reports/metrics/runs/`), `tools/run_doc_worked_examples.py` (real executed outputs in `docs/generated/worked_examples.json`), and `tools/generate_module_reference.py` (`70`-module §7.2 coverage in `05_module_reference.md`).
- Added §7.3 chapters: `01_overview.md`, `04_architecture.md`, `06_experiments.md` (with `<!-- AUTO_EXPERIMENT_TABLES -->` + §7.5b captions), `08_validation_and_limitations.md`, `09_maintenance_protocol.md`, `10_changelog.md`, `11_open_questions.md`, and `99_glossary_references.md`.
- Upgraded `tools/build_docx.py` with title-page/footer provenance (`version`, `build date`, `git commit`, `source SHA-256`), Markdown tables/code/alerts, embedded PNG figures, auto-injected §7.5 experiment tables, Appendix A AST API Reference, and `docs/generated/docs_hash.json` freshness manifest enforced by `scripts/make_pipeline.py docs-check`.
- Bumped `docs/VERSION` (`1.0.0 → 1.1.0`) and updated `tests/test_cdss_package.py`.

## [1.0.0] - 2026-12-19 (FYP Documentation Handover Release; Runtime Bundles `v2.5.1`)
- **P10 Robustness & Stress Testing:** Added `detect_unit_suspicion()` (`mg/dL <-> umol/L`, `°C <-> °F`, platelet units), `0–50%` MCAR & `Labs Missing / Vitals Present` stress curves, Diabetes prior-shift evaluation (`5%`, `10%`, `25%`), noise robustness summary, cross-model/seed spread table, and structured 7-item limitations table (`reports/tables/robustness_*.csv`, `reports/figures/p10_*.png`).
- **P11 Offline 9-Page Streamlit App & HL7 FHIR R4 (`GATE G7`):** Shipped schema-driven, Okabe-Ito colour-blind-accessible, EN/Urdu (RTL, pending native review) Streamlit app (`(a)`–`(i)`) with `@st.cache_resource` (`<1s` warm CPU UX), Kill-Switch score suppression, Patient-role redaction, live `AppTest` verification, `sys.path` cold-checkout bootstrap, and offline FHIR R4 `RiskAssessment` + contained `Observation` serialization (`TODO-VERIFY` official HL7 schema). Captured live PNG screenshots to `reports/figures/app_*.png`.
- **P12 QA Pyramid & Packaging (`GATE G8`):** Added `tests/test_p12_qa_and_determinism.py` (identical-seed bitwise determinism on `heart_failure`, hand-computed metric + mutation spot checks, Hypothesis property tests), `CITATION.cff` (`CC-BY-4.0`, `ODbL-1.0`), CPU-only `Dockerfile` exposing `8501`/`8000`, `make test-int` / `make streamlit-app` / `make docker-build` / `make docker-run`, and `<=10`-command `README.md` quickstart with measured hardware/latency profile.
- **P13 Handover & Traceability (`GATE G9`):** Added `src/cdss/eval/handover.py` exporting `reports/appendix/` CSV/PNG indices, dedicated `docs/source/08_future_work.md` (with full `L1–L11 -> D-001–D-022` traceability matrix + Qazi 2026 FL/DP, Khan 2024 CP-Net, prospective usability, HAAZIQ/local BHU data, survival analysis, bias audits, Urdu UX), and PDF export in `tools/build_docx.py` (`soffice` -> MS Word COM fallback). Note: package & model bundles remain `v2.5.1` to preserve verified bundle compatibility (`D-022`).

## [2.5.2] - 2026-12-08
- Completed repository cleanup removing legacy static prototypes (`ui/`, `stitch_interpretable_cdss_ui_design/`, root `index.html`, `package.json`, `inspect_datasets.py`), superseded `ml_pipeline/{preprocess,train_models}.py`, unused v1 `models/*_model.joblib`, `evaluation_report.json`, and scratch caches while preserving the React + PyInstaller desktop layout cleanly with normalized spacing (`h-8` controls, `top-24` sidebar/main offset, uniform `.cdss-*` cards/inputs/buttons).
- Implemented full §6 Phases `P4`–`P6` (`GATE G3` & `GATE G4`): fold-fitted `FoldMissingnessIndicator` / `IQRWinsorizer` (excluding clinically extreme markers), guarded `ClinicalDerivedTransformer` (with `TODO-VERIFY` CKD `bu` & WHO pregnancy guards), `FilterFeatureSelector`, P4.5 `reports/audit/leakage_<key>.json` reports, 5-seed TPE Optuna log-loss tuning, OOF Platt calibration (`isotonic` guarded to `n >= 1000`), 3 operating points (`F2`, `Sens>=0.90`, `DCA` band), pre-registered 1-SE selections, versioned `models/<key>/v2.5.1/` bundles, Nadeau–Bengio paired tests, learning curves, honest `INSUFFICIENT_EVIDENCE` subgroup reporting, and complete SMOTE calibration cost + native-NaN + small-n calibration ablation suite.

## [2.5.1] - 2026-12-07
- Added §4 canonical `src/cdss/` package namespace with Google-style docstrings, full type hints, and CLI entrypoints (`cdss.cli`), retaining `react_app/` + `ml_pipeline/` + `Interpretable-CDSS.exe` desktop runtime (`D-016`).
- Added §4 YAML hierarchies (`configs/datasets/*.yaml`, `configs/models/*.yaml`), `configs/canonical_schema.yaml` (§3.6), `Dockerfile`, versioned model directories (`models/<disease>/v2.5.0/`), `docs/VERSION`, and updated `Makefile` (`setup | data | train | explain | evaluate | app | test | check | docs | docs-check | all`).
- Achieved >=85% test coverage across `src/cdss/`, plus zero `ruff`, `black`, and `mypy` errors.

## [2.5.0] - 2026-12-07
- Completed §1–§3 alignment: `L1–L11` traceability, plug-in adapters/modules, Clinical Expectation & Too-Good-to-Be-True audits, Heart Failure temporal-leakage/parsimony/CPK ablations, Diabetes GroupKFold + prior-shift adjustment, CKD cleaning logs + soft-signal ablations, ED Triage `[SYNTHETIC]` group-aware audit, MIMIC-IV demo relational adapter, and CPU-only Windows `.exe`.
