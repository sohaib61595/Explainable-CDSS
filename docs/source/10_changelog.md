# Chapter 10: Changelog (`docs/source/10_changelog.md`, §7.3, §7.4)

All notable changes are recorded in reverse-chronological **Keep-a-Changelog** format. Synchronized with root `CHANGELOG.md` and `docs/VERSION`. Historical entries are preserved verbatim; superseded decisions are explicitly marked.

## [1.6.0] - 2026-12-21 — Admin Clinician Auth, Patient Analytics, Clean Clinician Sidebar & Anti-Overfit Remediation
### Added / Changed / Fixed
- Added salted-`scrypt` clinician account CRUD (`ml_pipeline/local_store.py`, `AdminClinicians.jsx`, `/api/clinicians`, `/api/auth/clinician-login`) + persistent shared patient registry, 17-feature cohort analytics, live batch scoring, feature inspector modal, and de-identified CSV export (`AdminPatientsAnalytics.jsx`, `/api/patients*`).
- Removed `Model & Care Label` and `Metrics & Governance` from the Clinician sidebar (Admin Console only) and wired the `Header.jsx` Alerts bell popover (`0` dead buttons across all 16 components).
- Retrained regularized `models/*_pipeline.joblib` + `src/models/train.py` defaults (`ANTI_OVERFIT_REMEDIATION_V160.json`): `heart_failure` CatBoost gap **`+0.1338 → +0.0488` (`−64%`)**, CV AUC **`0.7899 → 0.8057`**, LL `×1.32 → ×1.09`; `diabetes_early` XGBoost (`GroupKFold`) LL **`×4.03 → ×1.44` (`WELL_FITTED`)**, gap **`+0.0441 → +0.0300`**. Hallucination audit: monotonicity `4/4`, adversarial suppression `6/6`, Rx phrases `0`.
- Verified `8/8` headless Chrome + auth checks (`0` errors; `reports/qa/LIVE_UI_V160_RESULTS.json`) and cold-booted **`dist/Interpretable-CDSS.exe`** (`350,466,675` bytes / **`334.23 MiB`**, `37.55 s`, `dist/` preserved).
- Bumped `docs/VERSION` (`1.5.0 → 1.6.0`) and `tests/test_cdss_package.py`.

## [1.5.0] - 2026-12-21 — CarePath CDSS Dual-Theme UI Redesign & Preserved `dist/` EXE
### Added / Changed
- Redesigned React UI in dual-theme **CarePath CDSS** aesthetic (offline inline SVG medical-cross/shield logos + network mesh overlays): emerald-teal `ClinicianLogin` & `ClinicianDashboard`, navy-slate `AdminLogin` (6-box demo code, explicitly labeled local prototype session selector — not production IAM) & `AdminConsole` (live KPIs, Train/CV/Shuffled grouped bar chart from `shuffled_label_auc`, Governance bars, Audit table), `AuditLogsView`, `SystemHealthView`, full-height `Sidebar`, and sleek `left-64` `Header`.
- Zero fabricated clinical prescriptions, drug-interaction alerts, or fake user counts; all metrics, probabilities, TreeSHAP drivers, evidence cards (`Pending clinician review`), and audit logs come live from FastAPI.
- Verified `7/7` headless Chrome checks (`0` console/page/network errors; screenshots `reports/qa/screenshots/v150_*.png`).
- Rebuilt **`dist/Interpretable-CDSS.exe`** (`349,635,458` bytes / **`333.44 MiB`**), mirrored at root `Interpretable-CDSS.exe`, and **kept `dist/` intact**; true cold-boot smoke test passed (`52.76 s`, serves `index-DXvXFbKE.js`, all 4 models + `10` TreeSHAP steps + `3` evidence cards, `error_log_exists: false`).
- Updated `desktop/main_desktop.py` title, `docs/VERSION` (`1.4.0 → 1.5.0`), and `tests/test_cdss_package.py`.

## [1.4.0] - 2026-12-20 — Streamlined Sidebar, Direct Add Patient, Verified AUC-ROC Pills & Lean `.exe`
### Changed / Removed / Fixed
- Added direct **`Add New Patient`** action and **`All Patients Directory`** label in `Sidebar.jsx`; reduced bottom `MODEL & SAFETY` section to 2 tabs (**`Model & Care Label`** with verbatim §9 + *"Do Not Rely"* notice, and **`Metrics & Governance`** combining Appendix C / overfit metrics + `ER`/`SR` + adapted Schwarz `9/11` + live SHA-256 Audit Chain); deleted `GovernanceMetrics.jsx` and `UsageGuideAndNotice.jsx`.
- Added live AUC-ROC pills on `AllDiseasesOverview.jsx`, `PrimaryRiskSummary.jsx`, and `DatasetsAndModels.jsx`, cleanly distinguishing deployed live scorers (`lgbm` `0.9991`, `xgb` `0.9638`, `catboost` `0.7997`, `lgbm` `0.8870` `[SYNTHETIC]`) from P5 1-SE winners (`lr_l1` `1.0000`, `catboost` `0.9708`, `rf` `0.7973`, `xgb` `0.8913` `[SYNTHETIC]`).
- Lazy-imported `matplotlib` (`src/models/explain.py`) and `optuna` (`src/core/model_spec.py`), logged startup import tracebacks in `desktop/main_desktop.py`, excluded 15+ unused heavy libraries in `Interpretable-CDSS.spec`, and removed DLL duplication in `datas`.
- Rebuilt single-file root `Interpretable-CDSS.exe`: `447,897,428` bytes (`427.1 MiB`) → **`347,606,707` bytes (`331.5 MiB`, `-95.6 MiB`)**; verified cold boot (`33.68 s`), `index-Dal-OV5-.js`, `/api/models-info`, `/api/audit`, and live 4-model `/api/predict` + TreeSHAP (`10` steps) + `3` evidence cards with zero error log. Not compatible with Pentium 4 / 32-bit Windows.
- Bumped `docs/VERSION` (`1.3.1 → 1.4.0`) and `tests/test_cdss_package.py`.

## [1.3.1] - 2026-12-19 — Root Single-File `.exe` & Live React Resolution
### Changed
- Added `_resolve_live_or_bundled()` in `ml_pipeline/server.py` so `npm run build` updates display immediately inside `Interpretable-CDSS.exe` on next launch, with standalone `_MEIPASS` fallback.
- Switched `Interpretable-CDSS.spec` to single-file `--onefile` placing `Interpretable-CDSS.exe` directly at the project root (`dist/Interpretable-CDSS.exe` copy; `/*.exe` gitignored) and bundled `reports/governance` + `reports/qa`.
- Updated `desktop/main_desktop.py` error log path, `Makefile` `exe:` target, `README.md`, `docs/VERSION` (`1.3.0 → 1.3.1`), and `tests/test_cdss_package.py`.

## [1.3.0] - 2026-12-19 — Replaced React Sidebar Info Tabs With Real Metrics, Governance, Datasets & Usage Notice
### Changed / Removed
- Removed clunky `AboutModel.jsx`, `ClinicalGuidelines.jsx`, `PatientCounselling.jsx`, and `AuditHistory.jsx`; replaced them cleanly (same layout) with `EvaluationMetrics.jsx`, `GovernanceMetrics.jsx`, `DatasetsAndModels.jsx`, and `UsageGuideAndNotice.jsx`.
- Enriched FastAPI `/api/models-info` with live P5/P7/P8/P9/P10/P12, Model Cards, AI Care Labels, and QA overfit audit JSONs; added `204` `/favicon.ico` route (`0` console errors, `0` page errors in live Chrome).
- Bumped `docs/VERSION` (`1.2.2 → 1.3.0`) and updated `tests/test_cdss_package.py`.

## [1.2.2] - 2026-12-19 — Complete Test & Verification Results Log
### Automated CI & Pytest Suites
- `ruff check`: `All checks passed!` | `black --check`: `92 files would be left unchanged.` | `mypy src desktop --ignore-missing-imports`: `Success: no issues found in 114 source files`.
- `python scripts/make_pipeline.py check` (84 tests): `82 passed, 2 failed, 43 warnings in 351.25s` (`src/cdss` coverage **`86.74%`**); both failures were the old `temp: 36.8°C` test fixture caught by `QA-BUG-03`. After updating the fixture to `98.4°F`, `pytest tests/test_p11_streamlit_app.py -v` passed (**`8 passed, 35 warnings in 23.43s`**) and `check-only` passed (`docs-check freshness PASSED.`, `Governance ER Proxy: 0.9659 | SR Proxy: 1.0`, `ALL CHECKS PASSED CLEANLY.`).
- Prior suite runs: `test_p10_robustness.py` (`4 passed in 8.23s`), `test_p12_qa_and_determinism.py` (`5 passed in 10.60s`), `v1.2.0` 5-file batch (`38 passed in 184.02s`), `v1.0.0` full run (`83 passed in 339.48s`, `86.88%` coverage).

### Model Fit, Overfitting/Underfitting & Leakage (`reports/qa/TRUE_OVERFIT_AUDIT.json`)
- Underfitting: `0 / 11` | Target leakage: `0 / 11` (all shuffled-label AUCs `0.4679–0.5450`).
- `heart_failure`: `rf` (1-SE) `tr=0.9096 / cv=0.7980 (+0.1116, LL ×1.24, slope 1.283)` & `lgbm` `0.8880 / 0.7980 (+0.0901)` show small-n variance; `lr_l1` `0.8118 / 0.7790 (+0.0328, ECE_ef 0.0291, slope 0.993)` is well-fitted.
- `diabetes_early`: `catboost` (1-SE) `1.0000 / 0.9774 (LL ×3.34, slope 1.063)` & `lgbm` `0.9986 / 0.9595 (LL ×2.97)` show train-LL memorization; `lr_l1` `0.9820 / 0.9618 (LL ×1.42)` mild gap.
- `ckd`: `lr_l1` (1-SE) `1.0000 / 1.0000 (slope 9.553)` & `lgbm` `1.0000 / 0.9996 (LL ×5.65)` confirm near-separable label circularity.
- `ed_triage [SYNTHETIC]`: `xgb` (1-SE) `0.9946 / 0.8859 (+0.1087, LL ×2.51)` & `lgbm` `0.9935 / 0.8832 (+0.1103)` overfit synthetic interactions; `lr_l1` `0.8104 / 0.7590 (+0.0515)` mild gap.

### Hallucination, Security, Live UI, API & `.exe` (`reports/qa/QA_AUDIT_RESULTS.json`, `LIVE_UI_QA_RESULTS.json`)
- Archetype monotonicity: `4 / 4` PASS (`HF 8%→79%`, `DM @10% 3%→63%`, `CKD 11%→99%`, `ED [SYN] 29%→99%`).
- Adversarial/unit-error suppression: `8 / 8` blocked safely (`empty`, `creatinine=180`, `temp=37.2`, `spo2=150`, `age=250`, negative BP, kill-switch, `NaN/Inf`); XSS/SQLi no `500`.
- Narrative Rx/fabrication guard: PASS | Evidence KB citation/stub guard: PASS | Secrets scan: `0` hits | Audit/PII guard: PASS post-`QA-BUG-01` (`0` leaks, tamper detected).
- Streamlit live Chrome: `0` console/page errors or exceptions; 1 timing-sensitive assertion (`page_b_shows_fhir_expander`) returned `false` on the last run while mounting (passed earlier and in `test_p11_streamlit_app.py`).
- FastAPI (`127.0.0.1:8019`): `12 / 12` PASS (incl. `empty_payload_handled_safely: true`, prior-shift `10% → 92` vs `61.5% → 99`). React SPA loaded (`page_errors: []`, 1 harmless `/favicon.ico` `404`). `.exe`: `78,401,877` bytes, valid PE `MZ` header (GUI not launched in headless QA; rebuild via `make exe` for `QA-BUG-02`/`05`).

## [1.2.1] - 2026-12-19 — Deep SQA Defect Remediation
### Fixed
- **Privacy (`src/audit/privacy_aspect.py`):** Added `email`, `mobile`, `passport`, `mrn`, `ssn`, `patient_name`, `full_name` to `DIRECT_PII_FIELDS`.
- **API Safety (`ml_pipeline/server.py`):** Removed silent fabricated clinical defaults from `PatientData` (`exclude_none=True`), so empty `POST /api/predict {}` triggers safe fallback.
- **Compliance Gate (`src/data/missingness.py`):** Added `"temp": (90.0, 109.0)` alias catching `temp=37.2°C` inputs.
- **UI (`streamlit_app.py`, `react_app/src/services/api.js`):** Immediate RTL rerun + LTR scoping for sliders/JSON; dynamic same-origin API base outside Vite dev ports (`5173`/`4173`); rebuilt `react_app/dist/`.

## [1.2.0] - 2026-12-19 — Appendices A–D Alignment
### Added / Changed
- **Appendix A:** Updated `configs/global.yaml` with `ece_primary_binning`, `ece_secondary_binning`, `thresholds`, `explain`, `latency_budget_ms`, and verbatim §9 `disclaimer`.
- **Appendix C:** Added `expected_calibration_error_equal_frequency()` and exposed `ece` (`equal_frequency` primary) alongside `ece_equal_width` in `src/cdss/eval/metrics.py`.
- **Appendix D:** Added `data-profile`, `robustness`, `lint`, and `typecheck` targets to `Makefile` (all 19 Appendix D targets verified in `tests/test_p12_qa_and_determinism.py`).
- Bumped `docs/VERSION` (`1.1.1 → 1.2.0`) and synchronized `tests/test_cdss_package.py`.

## [1.1.1] - 2026-12-19 — Verbatim §9 Mandatory Disclaimer Audit Patch
### Fixed
- Replaced paraphrased notices with the **exact verbatim §9 Mandatory Disclaimer** on every Streamlit UI page (`en.yaml`), FHIR R4 export note & extension (`fhir.py`), Model Cards (`model_card.py`), AI Care Labels (`care_label.py`), regenerated `reports/governance/*.{json,md}`, `09_regulatory_disclaimer.md`, and the docs title page (`tools/build_docx.py`).
- Bumped `docs/VERSION` (`1.1.0 → 1.1.1`) and updated `tests/test_cdss_package.py` + `tests/test_p11_streamlit_app.py`.

## [1.1.0] - 2026-12-19 — Living Documentation Protocol Upgrade (§7)
### Added
- `docs/templates/module_doc_template.md` implementing the 11-section §7.2 module narrative template.
- `tools/export_run_records.py` exporting **42** canonical §7.5 experiment JSON records under `reports/metrics/runs/` (`37` P5 multi-seed runs + `5` P6 Heart Failure leakage/parsimony & CKD circularity ablations; unstored bootstrap CIs written honestly as `null`).
- `tools/run_doc_worked_examples.py` executing real calls across `src/cdss/` subpackages into `docs/generated/worked_examples.json`.
- Missing §7.3 chapters: `01_overview.md`, `04_architecture.md`, `06_experiments.md` (with `<!-- AUTO_EXPERIMENT_TABLES -->`), `08_validation_and_limitations.md`, `09_maintenance_protocol.md`, `10_changelog.md`, `11_open_questions.md`, and `99_glossary_references.md`.
- Expanded `05_module_reference.md` covering every module under `src/cdss/` (`70` modules, all 11 §7.2 narrative items + verified test references + executed worked examples).
### Changed
- Upgraded `tools/build_docx.py` with title-page & footer provenance (`version`, `build date`, `git commit`, `built-from source SHA-256`), Markdown table/code/alert rendering, embedded PNG figures (`reports/figures/*.png`), auto-injected §7.5 JSON tables, Appendix A AST API Reference across `src/cdss/`, and `docs/generated/docs_hash.json` freshness manifest.
- Updated `scripts/make_pipeline.py docs-check` to enforce SHA-256 freshness against `docs/generated/docs_hash.json`.
- Bumped `docs/VERSION` (`1.0.0 → 1.1.0`) and synchronized `tests/test_cdss_package.py` (`cdss.__version__ == "1.1.0"`).

## [1.0.0] - 2026-12-19 — FYP Handover Release (`P10`–`P13`, `GATE G7–G9`)
### Added
- **P10:** Unit-error detector (`detect_unit_suspicion`), `0–50%` MCAR & `Labs Missing` stress curves, Diabetes prior-shift evaluation (`5%/10%/25%`), cross-model/seed spread, and 7-item limitations table.
- **P11:** 9-page offline CPU Streamlit clinician app (`(a)`–`(i)`), Okabe-Ito symbols, EN/UR RTL (pending native review), Kill-Switch suppression, Patient-role redaction, HL7 FHIR R4 `RiskAssessment` + structural validator, and 9 live PNG screenshots (`reports/figures/app_*.png`).
- **P12:** `tests/test_p12_qa_and_determinism.py`, `CITATION.cff`, CPU-only `Dockerfile` (`8501`/`8000`), `Makefile` (`streamlit-app`, `test-int`, `docker-build`, `docker-run`), 8-command `README.md`, and `p12_hardware_profile.json`.
- **P13:** `reports/appendix/` handover bundle (`21` CSVs, `35` PNGs), `08_future_work.md` (`L1–L11 → D-001–D-022` matrix), and PDF export via `soffice` → Windows MS Word COM fallback.
### Notes
- Runtime pre-trained model bundles retain version directory `models/<key>/v2.5.1/` to preserve compatibility with verified artifacts (`D-022`).

## [2.5.2] - 2026-12-08
- Completed repository cleanup removing superseded prototypes while preserving the React + PyInstaller Windows `.exe`.
- Completed `P4`–`P9` (`GATE G3`–`G6`): leakage-free fold pipelines, 5-seed nested CV + 1-SE selection, P6 ablations/Nadeau–Bengio tests, P7 TreeSHAP/LIME/EBM/CART/latency engine, P8 offline BM25/TF-IDF guideline KB, and P9 GORE/audit-chain/kill-switch governance.

## [2.5.1] - 2026-12-07
- Added canonical `src/cdss/` package layout, YAML hierarchies, `configs/canonical_schema.yaml`, `Dockerfile`, and `>=85%` coverage gate.

## [2.5.0] - 2026-12-07
- Completed §1–§3 alignment: `L1–L11` traceability, plug-in adapters, Clinical Expectation & Too-Good-to-Be-True audits, HF `time` leakage exclusion, Diabetes GroupKFold + prior shift, CKD cleaning log, ED `[SYNTHETIC]` group audit, and Windows `.exe`.
