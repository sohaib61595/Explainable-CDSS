# Chapter 10: Changelog (`docs/source/10_changelog.md`, §7.3, §7.4)

All notable changes are recorded in reverse-chronological **Keep-a-Changelog** format. Synchronized with root `CHANGELOG.md` and `docs/VERSION`. Historical entries are preserved verbatim; superseded decisions are explicitly marked.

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
