# Chapter 5: Module Reference & Phased Status (`docs/source/05_module_reference.md`, §7.2)

**Documentation Version:** `v1.1.0` (`docs/VERSION`) | **Runtime Model Bundles:** `v2.5.1`
**Coverage:** Every Python module under `src/cdss/` (70 modules) documented using the 11-item template (`docs/templates/module_doc_template.md`). Exact AST-extracted signatures appear in **Appendix A**.

## 5.1 Phase Execution Status (`P0`–`P13`)

| Phase | Gate | Status | Key Delivered Artifacts |
| :--- | :---: | :---: | :--- |
| P0 Scaffold & Tooling | `G0` | Done | `pyproject.toml`, `Makefile`, `src/cdss/{config,seeds,logging_utils,cli}.py`, `tools/build_docx.py` |
| P1 Data Discovery | `G1` | Done | `data_cards/*.md`, `reports/tables/profile_*.csv`, `docs/source/03_datasets.md` |
| P2 Schema & Adapters | `G2` | Done | `src/cdss/data/{schema,cleaning,validation,registry}.py`, `adapters/*` |
| P3 Splitting & Leakage | — | Done | `src/cdss/data/splits.py`, `reports/tables/splits_*.csv` |
| P4 / P4.5 Feature Pipe & Audit | `G3` | Done | `src/cdss/features/*`, `reports/audit/leakage_*.json` |
| P5 Multi-Seed CV & 1-SE | — | Done | `src/cdss/models/*`, `models/<key>/v2.5.1/`, `reports/metrics/runs/*.json` |
| P6 Predictive Eval & Ablations | `G4` | Done | `src/cdss/eval/{metrics,bootstrap,dca,comparison,fairness,ablations}.py` |
| P7 Explainability Engine | `G5` | Done | `src/cdss/explain/*`, `reports/metrics/p7_explainability_summary.json` |
| P8 Offline Evidence KB | — | Done | `src/cdss/evidence/*`, `reports/tables/p8_spot_check_table.csv` |
| P9 Governance & Security | `G6` | Done | `src/cdss/governance/*`, `reports/figures/p9_fault_tree.png` |
| P10 Robustness & Stress | — | Done | `src/cdss/eval/robustness.py`, `reports/tables/robustness_*.csv` |
| P11 Streamlit + FHIR R4 | `G7` | Done | `src/cdss/app/*`, `src/cdss/interop/fhir.py`, `reports/figures/app_*.png` |
| P12 QA & Packaging | `G8` | Done | `CITATION.cff`, `Dockerfile`, `tests/test_p12_qa_and_determinism.py` |
| P13 Handover & Living Docs | `G9` | Done | `reports/appendix/`, `docs/source/08_future_work.md`, `tools/build_docx.py` (`v1.1.0`) |

## 5.2 Per-Module Narrative Documentation (`src/cdss/`, §7.2)

### `cdss.app.components` (`src/cdss/app/components.py`)

- **Purpose & Why It Exists:** Schema-driven UI metadata, accessibility helpers, colour-blind bands & i18n loader (`cdss.app.components`). — §6 P11 (`D-022`, `L11`, `GATE G7`): schema-driven, colour-blind-accessible, bilingual EN/Urdu RTL 9-page offline CPU Streamlit clinician application.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `load_i18n_bundle(lang: str='en') -> Dict[str, Any]`; `get_accessible_band_info(prob_pct: float) -> Dict[str, str]`; `get_schema_driven_intake_fields() -> List[Dict[str, Any]]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Bootstrap `sys.path` and cap BLAS/OpenMP threads (`=1`). 2. Cache models/cards/i18n once via `@st.cache_resource` and synthetic ED queue via `@st.cache_data`. 3. Render pages `(a)`–`(i)` with Okabe-Ito symbols (`[LOW]`/`[MOD]`/`[HIGH]`/`[CRIT]`), Kill-Switch suppression, Patient redaction, What-If associational warning, and FHIR R4 export.
- **Configuration Keys & Defaults:** `src/cdss/app/i18n/{en,ur}.yaml`, `configs/global.yaml` risk bands, Streamlit port `8501`.
- **Edge Cases & Failure Modes:** Manual Kill-Switch or compliance failure hides all probabilities behind `FALLBACK_USER_MESSAGE`; Patient role cannot access Audit Log or hashes; Urdu shows `pending native-speaker clinician review`.
- **Leakage, Privacy & Safety Considerations:** No treatment recommendations; ED Triage Queue prominently flagged `SYNTHETIC DATA ONLY`.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p11_streamlit_app.py::test_fhir_r4_risk_assessment_and_bundle_structure`
- **Worked Example (Executed Code Output):** Call: `get_accessible_band_info(62.4)` → Output: `{"hex": "#D55E00", "symbol": "[HIGH / REVIEW]", "badge": "HIGH RISK (50\u201369%)", "key": "high"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.app.pages` (`src/cdss/app/pages.py`)

- **Purpose & Why It Exists:** Shared multi-page controllers for Streamlit & FastAPI UI backends (`cdss.app.pages`, §4, P11). — §6 P11 (`D-022`, `L11`, `GATE G7`): schema-driven, colour-blind-accessible, bilingual EN/Urdu RTL 9-page offline CPU Streamlit clinician application.
- **Position in the Pipeline:** Upstream imports ← `cdss.app.components`, `cdss.config`, `cdss.data.schema`, `cdss.evidence.retriever`, `cdss.governance.audit_log` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `run_patient_assessment(patient_payload: Dict[str, Any], lang: str='en') -> Dict[str, Any]`; `inspect_input_data_quality(patient_payload: Dict[str, Any]) -> Dict[str, Any]`; `evaluate_what_if_scenario(base_payload: Dict[str, Any], feature_key: str, new_value: Any, lang: str='en') -> Dict[str, Any]`; `load_ed_triage_queue_preview(max_rows: int=30) -> pd.DataFrame`; `get_audit_entries_for_viewer(role: str, log_path: Optional[Path]=None) -> Dict[str, Any]`; `retrieve_evidence_for_result(prediction: Dict[str, Any], top_k: int=3) -> List[Dict[str, Any]]`; `load_governance_bundles_for_ui() -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Bootstrap `sys.path` and cap BLAS/OpenMP threads (`=1`). 2. Cache models/cards/i18n once via `@st.cache_resource` and synthetic ED queue via `@st.cache_data`. 3. Render pages `(a)`–`(i)` with Okabe-Ito symbols (`[LOW]`/`[MOD]`/`[HIGH]`/`[CRIT]`), Kill-Switch suppression, Patient redaction, What-If associational warning, and FHIR R4 export.
- **Configuration Keys & Defaults:** `src/cdss/app/i18n/{en,ur}.yaml`, `configs/global.yaml` risk bands, Streamlit port `8501`.
- **Edge Cases & Failure Modes:** Manual Kill-Switch or compliance failure hides all probabilities behind `FALLBACK_USER_MESSAGE`; Patient role cannot access Audit Log or hashes; Urdu shows `pending native-speaker clinician review`.
- **Leakage, Privacy & Safety Considerations:** No treatment recommendations; ED Triage Queue prominently flagged `SYNTHETIC DATA ONLY`.
- **Tests Covering It:** `test_p11_streamlit_app.py::test_fhir_r4_risk_assessment_and_bundle_structure`, `test_p11_streamlit_app.py::test_fhir_validator_catches_invalid_structures`, `test_p11_streamlit_app.py::test_accessible_colorblind_bands_and_cohort_populations`, `test_p11_streamlit_app.py::test_golden_bilingual_narrative_and_warm_cpu_latency`, `test_p11_streamlit_app.py::test_pages_helpers_what_if_unit_alerts_and_audit_rbac`, `test_p11_streamlit_app.py::test_streamlit_apptest_all_9_pages_smoke`
- **Worked Example (Executed Code Output):** Call: `get_accessible_band_info(62.4)` → Output: `{"hex": "#D55E00", "symbol": "[HIGH / REVIEW]", "badge": "HIGH RISK (50\u201369%)", "key": "high"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.app.streamlit_app` (`src/cdss/app/streamlit_app.py`)

- **Purpose & Why It Exists:** Full 9-page offline CPU-only Streamlit Clinician Application (`cdss.app.streamlit_app`, P11, GATE G7). — §6 P11 (`D-022`, `L11`, `GATE G7`): schema-driven, colour-blind-accessible, bilingual EN/Urdu RTL 9-page offline CPU Streamlit clinician application.
- **Position in the Pipeline:** Upstream imports ← `cdss.app.components`, `cdss.app.pages`, `cdss.config`, `cdss.explain.narrative`, `cdss.governance.audit_log`, `cdss.governance.killswitch` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `build_streamlit_view_model(patient_payload: Dict[str, Any], lang: str='en') -> Dict[str, Any]`; `get_cached_cdss_resources() -> Dict[str, Any]`; `render_streamlit_app() -> None`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Bootstrap `sys.path` and cap BLAS/OpenMP threads (`=1`). 2. Cache models/cards/i18n once via `@st.cache_resource` and synthetic ED queue via `@st.cache_data`. 3. Render pages `(a)`–`(i)` with Okabe-Ito symbols (`[LOW]`/`[MOD]`/`[HIGH]`/`[CRIT]`), Kill-Switch suppression, Patient redaction, What-If associational warning, and FHIR R4 export.
- **Configuration Keys & Defaults:** `src/cdss/app/i18n/{en,ur}.yaml`, `configs/global.yaml` risk bands, Streamlit port `8501`.
- **Edge Cases & Failure Modes:** Manual Kill-Switch or compliance failure hides all probabilities behind `FALLBACK_USER_MESSAGE`; Patient role cannot access Audit Log or hashes; Urdu shows `pending native-speaker clinician review`.
- **Leakage, Privacy & Safety Considerations:** No treatment recommendations; ED Triage Queue prominently flagged `SYNTHETIC DATA ONLY`.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p11_streamlit_app.py::test_fhir_r4_risk_assessment_and_bundle_structure`
- **Worked Example (Executed Code Output):** Call: `get_accessible_band_info(62.4)` → Output: `{"hex": "#D55E00", "symbol": "[HIGH / REVIEW]", "badge": "HIGH RISK (50\u201369%)", "key": "high"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.cli` (`src/cdss/cli.py`)

- **Purpose & Why It Exists:** Command-line entry point for the `cdss` package (§6 P0: `python -m cdss.cli <cmd>`). — §6 P0 core foundation (`D-016`): Pydantic YAML config validation, deterministic seeding, zero-PII JSON logging, and CLI dispatch.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `run_cli(argv: Optional[List[str]]=None) -> int`; `main() -> None`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load YAML via `yaml.safe_load` and validate types/bounds with Pydantic. 2. Seed Python `random`, NumPy, and tree estimators identically (`seed=42`). 3. Strip row values before structured JSON logging.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `reproducibility.seed=42`, `performance.max_inference_latency_ms_per_patient=50.0` (chosen for interactive BHU CPU laptops).
- **Edge Cases & Failure Modes:** Missing YAML raises `FileNotFoundError`; negative seed raises `ValueError`; `--dry-run` avoids heavy pipeline jobs.
- **Leakage, Privacy & Safety Considerations:** Zero row-level PHI/PII is emitted to logs; no hardcoded paths or magic numbers.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p0_p3_gates.py::test_p0_pydantic_configs_cli_and_docx`
- **Worked Example (Executed Code Output):** Call: `load_validated_global_config().reproducibility.seed` → Output: `{"seed": 42, "latency_budget_ms": 50.0, "risk_bands_keys": ["low_max", "moderate_max", "high_max"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.config` (`src/cdss/config.py`)

- **Purpose & Why It Exists:** Pydantic-validated configuration loader for global, schema, dataset, and model YAMLs (§4, §5, §6 P0). — §6 P0 core foundation (`D-016`): Pydantic YAML config validation, deterministic seeding, zero-PII JSON logging, and CLI dispatch.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `class ReproducibilityConfig`; `class CrossValidationConfig`; `class PerformanceConfig`; `class RiskBandsConfig`; `class GlobalConfigModel`; `class DatasetConfigModel`; `load_yaml_config(path: Path) -> Dict[str, Any]`; `load_validated_global_config(path: Optional[Path]=None) -> GlobalConfigModel` (+5 more in Appendix A). Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load YAML via `yaml.safe_load` and validate types/bounds with Pydantic. 2. Seed Python `random`, NumPy, and tree estimators identically (`seed=42`). 3. Strip row values before structured JSON logging.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `reproducibility.seed=42`, `performance.max_inference_latency_ms_per_patient=50.0` (chosen for interactive BHU CPU laptops).
- **Edge Cases & Failure Modes:** Missing YAML raises `FileNotFoundError`; negative seed raises `ValueError`; `--dry-run` avoids heavy pipeline jobs.
- **Leakage, Privacy & Safety Considerations:** Zero row-level PHI/PII is emitted to logs; no hardcoded paths or magic numbers.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p0_p3_gates.py::test_p0_pydantic_configs_cli_and_docx`
- **Worked Example (Executed Code Output):** Call: `load_validated_global_config().reproducibility.seed` → Output: `{"seed": 42, "latency_budget_ms": 50.0, "risk_bands_keys": ["low_max", "moderate_max", "high_max"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.adapters.base` (`src/cdss/data/adapters/base.py`)

- **Purpose & Why It Exists:** Base dataset adapter alias under `cdss.data.adapters.base` (§2.2, §4). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** Internal helpers / re-exports (see Appendix A). Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** Covered indirectly via integration/pipeline suites (`tests/test_p0_p3_gates.py`–`test_p12_qa_and_determinism.py`).
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.adapters.ckd` (`src/cdss/data/adapters/ckd.py`)

- **Purpose & Why It Exists:** Chronic Kidney Disease (UCI #336, Apollo Tamil Nadu, India) adapter (`cdss.data.adapters`, §3.3, §4). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `get_ckd_adapter(base_dir: Optional[Path]=None) -> ConfigDrivenDiseaseAdapter`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** Covered indirectly via integration/pipeline suites (`tests/test_p0_p3_gates.py`–`test_p12_qa_and_determinism.py`).
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.adapters.diabetes_early` (`src/cdss/data/adapters/diabetes_early.py`)

- **Purpose & Why It Exists:** Early-Stage Diabetes (UCI #529, Sylhet, Bangladesh) adapter (`cdss.data.adapters`, §3.2, §4). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `get_diabetes_early_adapter(base_dir: Optional[Path]=None) -> ConfigDrivenDiseaseAdapter`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** Covered indirectly via integration/pipeline suites (`tests/test_p0_p3_gates.py`–`test_p12_qa_and_determinism.py`).
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.adapters.ed_triage` (`src/cdss/data/adapters/ed_triage.py`)

- **Purpose & Why It Exists:** ED Triage [SYNTHETIC] (MIMIC-IV-ED Demo augmented cohort) adapter (`cdss.data.adapters`, §3.4, §4). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `get_ed_triage_adapter(base_dir: Optional[Path]=None) -> ConfigDrivenDiseaseAdapter`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** Covered indirectly via integration/pipeline suites (`tests/test_p0_p3_gates.py`–`test_p12_qa_and_determinism.py`).
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.adapters.heart_failure` (`src/cdss/data/adapters/heart_failure.py`)

- **Purpose & Why It Exists:** Heart Failure (UCI #519, Faisalabad, Pakistan) adapter under `cdss.data.adapters` (§3.1, §4). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `get_heart_failure_adapter(base_dir: Optional[Path]=None) -> ConfigDrivenDiseaseAdapter`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** Covered indirectly via integration/pipeline suites (`tests/test_p0_p3_gates.py`–`test_p12_qa_and_determinism.py`).
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.adapters.mimic_demo` (`src/cdss/data/adapters/mimic_demo.py`)

- **Purpose & Why It Exists:** MIMIC-IV Clinical Database Demo (ODbL 1.0) relational adapter wrapper (`cdss.data.adapters`, §3.5, §4). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** Internal helpers / re-exports (see Appendix A). Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** Covered indirectly via integration/pipeline suites (`tests/test_p0_p3_gates.py`–`test_p12_qa_and_determinism.py`).
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.cleaning` (`src/cdss/data/cleaning.py`)

- **Purpose & Why It Exists:** Stateless deterministic cleaning utilities & rule count logger (`cdss.data.cleaning`, §3.3, §6 P2). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `normalize_cell_token(val: Any) -> Any`; `normalize_column_names(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]`; `clean_dataframe_with_audit(df_raw: pd.DataFrame, dataset_key: str, save_json: bool=False, out_dir: Optional[Path]=None) -> Tuple[pd.DataFrame, Dict[str, Any]]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p0_p3_gates.py::test_p0_pydantic_configs_cli_and_docx`
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.leakage_audit` (`src/cdss/data/leakage_audit.py`)

- **Purpose & Why It Exists:** Automated §6 P4.5 'Too-good-to-be-true' & leakage-guard auditor (`cdss.data.leakage_audit`, GATE G3). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.data.registry`, `cdss.data.splits`, `cdss.features.pipelines`, `cdss.seeds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `scan_univariate_aurocs(X_df: pd.DataFrame, y: np.ndarray, flag_threshold: float=0.95) -> Dict[str, Any]`; `run_target_permutation_check(dataset_key: str, X_df: pd.DataFrame, y: np.ndarray, groups: Optional[np.ndarray]=None, n_permutations: int=5, seed: Optional[int]=None) -> Dict[str, Any]`; `run_fit_contamination_probe(dataset_key: str, X_df: pd.DataFrame) -> Dict[str, Any]`; `run_duplicate_leak_probe(dataset_key: str, X_df: pd.DataFrame, y: np.ndarray, groups: Optional[np.ndarray], seed: int) -> Dict[str, Any]`; `audit_dataset_leakage(dataset_key: str, out_dir: Optional[Path]=None, seed: Optional[int]=None) -> Dict[str, Any]`; `run_all_leakage_audits(out_dir: Optional[Path]=None) -> Dict[str, Dict[str, Any]]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`, `test_p4_to_p6_gates.py::test_p4_leak_free_transformers_and_contamination_isolation`, `test_p4_to_p6_gates.py::test_p45_leakage_audit_reports_exist_and_pass`, `test_p4_to_p6_gates.py::test_p5_baselines_calibration_thresholds_one_se_and_determinism`, `test_p4_to_p6_gates.py::test_p6_hand_computed_toy_metrics_and_nadeau_bengio`, `test_p4_to_p6_gates.py::test_p4_to_p6_engine_paths_and_tmp_exports`
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.provenance` (`src/cdss/data/provenance.py`)

- **Purpose & Why It Exists:** Immutable raw-file SHA-256 verification and provenance disclosure (`cdss.data.provenance`, §3, §4). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `compute_file_sha256(filepath: Path) -> str`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.registry` (`src/cdss/data/registry.py`)

- **Purpose & Why It Exists:** Auto-discovery dataset registry & canonical `load(key)` helper (`cdss.data.registry`, §2.2, §6 P2). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.data.schema` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `load_registered_adapters(use_canonical_dir: bool=True, base_dir: Optional[Path]=None) -> Dict[str, ConfigDrivenDiseaseAdapter]`; `load(dataset_key: str, base_dir: Optional[Path]=None) -> Tuple[pd.DataFrame, np.ndarray, List[FeatureSpec]]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p0_p3_gates.py::test_p0_pydantic_configs_cli_and_docx`
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.schema` (`src/cdss/data/schema.py`)

- **Purpose & Why It Exists:** Canonical FeatureSpec & Pandera schema validation under `cdss.data.schema` (§3.6, §6 P2). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `class FeatureSpec`; `build_feature_specs(adapter: ConfigDrivenDiseaseAdapter) -> List[FeatureSpec]`; `validate_against_adapter(adapter: ConfigDrivenDiseaseAdapter, df_features: pd.DataFrame) -> pd.DataFrame`; `get_overlapping_concepts() -> List[str]`; `detect_unit_suspicion(patient_record: dict) -> List[str]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p0_p3_gates.py::test_p0_pydantic_configs_cli_and_docx`
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.splits` (`src/cdss/data/splits.py`)

- **Purpose & Why It Exists:** Leakage-free repeated, stratified, nested, and group-aware CV splitters (`cdss.data.splits`, §3, §6 P3). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.seeds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `compute_dataset_groups(dataset_key: str, X: pd.DataFrame) -> Optional[np.ndarray]`; `iter_cv_splits(X: np.ndarray, y: np.ndarray, n_splits: int=5, n_repeats: int=3, groups: Optional[np.ndarray]=None, seed: Optional[int]=None) -> Iterator[Tuple[np.ndarray, np.ndarray]]`; `make_cv(dataset_key: str, seed: Optional[int]=None) -> Dict[str, Any]`; `export_split_diagnostics(dataset_key: str, X: pd.DataFrame, y: np.ndarray, groups: Optional[np.ndarray]=None, out_dir: Optional[Path]=None) -> Path`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p0_p3_gates.py::test_p0_pydantic_configs_cli_and_docx`
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.data.validation` (`src/cdss/data/validation.py`)

- **Purpose & Why It Exists:** Pre-inference clinical plausibility validation under `cdss.data.validation` (L3, §3.4, §4). — §3 & §6 P1–P3 (`D-004`, `D-005`, `D-015`, `D-021`): canonical `FeatureSpec`, self-registering plug-in adapters, deterministic logged cleaning, Pandera compliance gate, unit-suspicion checks, and group-aware CV splitting.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `validate_patient_telemetry(record: Dict[str, Any], required_fields: Optional[List[str]]=None, max_missing_fraction: Optional[float]=None) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load immutable raw CSV/tables (`SHA-256` verified). 2. Clean deterministically (strip tabs/spaces, `? -> NaN`, `yes/no -> 1/0`, numeric coercion). 3. Validate via Pandera & physiological/unit bounds. 4. Construct `RepeatedStratifiedKFold` or duplicate/lineage `StratifiedGroupKFold` (`0` group overlap).
- **Configuration Keys & Defaults:** `configs/datasets/*.yaml` & `configs/canonical_schema.yaml`: per-dataset deny-lists (`time` on HF, post-triage fields on ED), valid ranges, duplicate policies.
- **Edge Cases & Failure Modes:** Corrupted strings, impossible vitals (`o2sat > 100`, `temp 37.2` where `°F` expected), and creatinine `µmol/L` vs `mg/dL` confusion trigger warnings/gate blocks.
- **Leakage, Privacy & Safety Considerations:** Enforces leakage deny-lists before fit; flags raw provenance (`heart_failure` only Pakistani; `ed_triage` `[SYNTHETIC]`).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `X, y, specs = cdss.data.registry.load("heart_failure")` → Output: `{"X_shape": [299, 11], "y_positives": 96, "n_specs": 13, "deny_listed": ["target", "time"], "version_file_sha256_prefix": "1575e1af4a95"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.ablations` (`src/cdss/eval/ablations.py`)

- **Purpose & Why It Exists:** P6 Ablation Grid, Subgroup Evaluation & Learning Curves Runner (`cdss.eval.ablations`, §6 P6, GATE G4). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.data.registry`, `cdss.data.splits`, `cdss.eval.comparison`, `cdss.eval.fairness`, `cdss.eval.metrics` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `run_all_p6_ablations(out_dir: Optional[Path]=None, seed: Optional[int]=None) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.bootstrap` (`src/cdss/eval/bootstrap.py`)

- **Purpose & Why It Exists:** Non-parametric percentile bootstrap confidence intervals (`cdss.eval.bootstrap`, Rule #4, §4, P6). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.seeds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `bootstrap_percentile_ci(y_true: np.ndarray, y_prob: np.ndarray, metric_fn: Callable[[np.ndarray, np.ndarray], float], n_boot: int=2000, ci_level: float=0.95, seed: Optional[int]=None) -> Dict[str, float]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.calibration_eval` (`src/cdss/eval/calibration_eval.py`)

- **Purpose & Why It Exists:** Calibration reliability slope, intercept & equal-width ECE helpers (`cdss.eval.calibration_eval`, L4, §4, P6). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** Internal helpers / re-exports (see Appendix A). Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.comparison` (`src/cdss/eval/comparison.py`)

- **Purpose & Why It Exists:** Statistical model comparison (Nadeau-Bengio corrected t-test) & learning curves (`cdss.eval.comparison`, P6). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.data.registry`, `cdss.data.splits`, `cdss.seeds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `nadeau_bengio_corrected_ttest(metric_diffs: Sequence[float], n_train: int, n_test: int) -> Dict[str, Any]`; `compute_learning_curve_data(dataset_key: str, pipeline_factory: Callable[[], Any], fractions: Sequence[float]=(0.3, 0.5, 0.7, 0.85, 1.0), n_splits: int=5, seed: Optional[int]=None) -> List[Dict[str, Any]]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`, `test_p4_to_p6_gates.py::test_p4_leak_free_transformers_and_contamination_isolation`, `test_p4_to_p6_gates.py::test_p45_leakage_audit_reports_exist_and_pass`, `test_p4_to_p6_gates.py::test_p5_baselines_calibration_thresholds_one_se_and_determinism`, `test_p4_to_p6_gates.py::test_p6_hand_computed_toy_metrics_and_nadeau_bengio`, `test_p4_to_p6_gates.py::test_p4_to_p6_engine_paths_and_tmp_exports`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.dca` (`src/cdss/eval/dca.py`)

- **Purpose & Why It Exists:** Decision-Curve Analysis (DCA) Net Benefit over disease-specific threshold ranges (`cdss.eval.dca`, L4, P6). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `evaluate_clinical_utility_dca(y_true: np.ndarray, y_prob: np.ndarray, dataset_key: str, n_points: int=9) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.fairness` (`src/cdss/eval/fairness.py`)

- **Purpose & Why It Exists:** Subgroup performance & statistical-power fairness auditing (`cdss.eval.fairness`, L8, §4, P6). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.eval.bootstrap` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `evaluate_subgroups_honestly(dataset_key: str, X_df: pd.DataFrame, y: np.ndarray, oof_probs: np.ndarray, n_boot: int=500, seed: int=42) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.handover` (`src/cdss/eval/handover.py`)

- **Purpose & Why It Exists:** P13 FYP Handover Appendix Exporter (`cdss.eval.handover`, GATE G9). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.eval.metrics` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `measure_hardware_and_runtime_profile() -> Dict[str, Any]`; `export_p13_handover_appendix(out_dir: Path | None=None) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.latency` (`src/cdss/eval/latency.py`)

- **Purpose & Why It Exists:** CPU inference, TreeSHAP & narrative latency benchmarking (`cdss.eval.latency`, Rule #9, §4, P7). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.explain.narrative`, `cdss.explain.shap_engine` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `measure_cpu_inference_latency_ms(pipeline: Any, X_sample: Any, n_runs: int=10) -> Dict[str, Any]`; `benchmark_p7_end_to_end_latency(pipeline: Any, X_eval: Any, feature_names: Sequence[str], n_patients: int=1000) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.metrics` (`src/cdss/eval/metrics.py`)

- **Purpose & Why It Exists:** Comprehensive predictive discrimination, log-loss & operating-point metrics (`cdss.eval.metrics`, P6). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.models.thresholds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `compute_binary_classification_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float=0.5) -> Dict[str, float]`; `compute_comprehensive_predictive_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float=0.5, ece_bins: int=10) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p12_qa_and_determinism.py::test_training_determinism_identical_seed_bitwise_equal`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.reporting` (`src/cdss/eval/reporting.py`)

- **Purpose & Why It Exists:** Structured CSV table & publication figure exporters (`cdss.eval.reporting`, §4, §6 P6). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `export_summary_metrics_csv(out_path: Path=PROJECT_ROOT / 'reports' / 'tables' / 'model_summary.csv') -> Path`; `export_all_p5_p6_tables_and_figures(root_dir: Path=PROJECT_ROOT) -> Dict[str, Path]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.eval.robustness` (`src/cdss/eval/robustness.py`)

- **Purpose & Why It Exists:** Phase P10 comprehensive robustness, missingness, unit-error, prior-shift & spread suite (`cdss.eval.robustness`). — §6 P6, P10, P12, P13 (`D-019`, `D-021`, `D-022`, `L4`, `L8`): exact predictive metrics, bootstrap CIs, calibration, DCA Net Benefit, Nadeau–Bengio paired tests, subgroup power guards, robustness stress tests, CPU latency profiling, and FYP appendix handover.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.data.schema`, `cdss.eval.calibration_eval`, `cdss.seeds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `evaluate_p10_missingness_and_labs_stress(out_tables_dir: Optional[Path]=None, out_figures_dir: Optional[Path]=None, seed: int=42) -> List[Dict[str, Any]]`; `export_p10_noise_summary(out_tables_dir: Optional[Path]=None) -> List[Dict[str, Any]]`; `evaluate_p10_unit_error_injection(out_tables_dir: Optional[Path]=None) -> List[Dict[str, Any]]`; `evaluate_p10_diabetes_prior_shift(target_prevalences: Sequence[float]=(0.05, 0.1, 0.25), out_tables_dir: Optional[Path]=None, out_figures_dir: Optional[Path]=None, seed: int=42) -> List[Dict[str, Any]]`; `export_p10_cross_model_and_seed_sensitivity(out_tables_dir: Optional[Path]=None) -> List[Dict[str, Any]]`; `export_p10_limitations_table(out_tables_dir: Optional[Path]=None) -> List[Dict[str, str]]`; `run_p10_robustness_suite(out_metrics_dir: Optional[Path]=None, out_tables_dir: Optional[Path]=None, out_figures_dir: Optional[Path]=None) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Compute AUROC, AUPRC, Log-Loss, Brier `mean((p-y)^2)`, ECE `sum((n_b/N)*|acc_b - conf_b|)`, slope/intercept, and F2. 2. DCA Net Benefit `TP/N - (FP/N)*(p_t/(1-p_t))`. 3. Nadeau–Bengio corrected variance `(1/K + n_test/n_train) * s^2`. 4. Export `reports/appendix/` CSV/PNG indices & hardware profile.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `bootstrap_b=2000`, `ece_bins=10`, `dca_thresholds`, `subgroup_min_n`.
- **Edge Cases & Failure Modes:** Single-class arrays raise `ValueError`; small subgroups (`HF age < 45, n=18`) return `INSUFFICIENT_EVIDENCE`; missing optional CLIs (`docker`, `soffice`) logged honestly.
- **Leakage, Privacy & Safety Considerations:** ED Triage outputs carry `[SYNTHETIC]` tags across tables, figures, and indices.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p10_robustness.py::test_p10_unit_error_injection_and_suspicion_detector`
- **Worked Example (Executed Code Output):** Call: `compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)` → Output: `{"roc_auc": 1.0, "auprc": 1.0, "brier_score": 0.085, "ece": 0.25}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.evidence.cards` (`src/cdss/evidence/cards.py`)

- **Purpose & Why It Exists:** Curated P8 evidence card validator & YAML/JSON loader (`cdss.evidence.cards`, L5, §4, P8). — §6 P8 (`D-007`, `L5`): offline deterministic guideline card validation, hybrid BM25 + TF-IDF retrieval over top SHAP drivers, and blank-supervisor spot-check export.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `class EvidenceCardSpec`; `load_kb_evidence_cards(kb_dir: Optional[Path]=None, include_stubs: bool=True) -> List[EvidenceCardSpec]`; `load_evidence_cards() -> List[Dict[str, Any]]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Validate YAML cards (`<= 40`-word paraphrase, source citation, `verified_by`). 2. Build query from top-8 SHAP drivers + clinical synonyms. 3. Score cards using `BM25Okapi` + `TfidfVectorizer` cosine + exact `linked_features` fallback.
- **Configuration Keys & Defaults:** `src/cdss/evidence/kb/*.yaml` (9 active cards + 3 Pakistan `TODO-VERIFY` stubs); `include_stubs=False` default for UI.
- **Edge Cases & Failure Modes:** Unopened local protocols stay marked `TODO-VERIFY`; zero-token driver fallback matches `linked_features` directly.
- **Leakage, Privacy & Safety Considerations:** 100% offline with zero network downloads; every displayed claim shows `pending clinician review` badge until signed off.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`
- **Worked Example (Executed Code Output):** Call: `KBEvidenceRetriever(include_stubs=False).retrieve_for_top_drivers([{"feature":"serum_creatinine"}], "Chronic Kidney Disease", top_k=2)` → Output: `[{"id": "EV-CKD-01", "review_status": "pending clinician review"}, {"id": "EV-HF-02", "review_status": "pending clinician review"}]`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.evidence.evaluator` (`src/cdss/evidence/evaluator.py`)

- **Purpose & Why It Exists:** Phase P8 evidence retrieval concordance & supervisor spot-check exporter (`cdss.evidence.evaluator`). — §6 P8 (`D-007`, `L5`): offline deterministic guideline card validation, hybrid BM25 + TF-IDF retrieval over top SHAP drivers, and blank-supervisor spot-check export.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.evidence.cards`, `cdss.evidence.retriever` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `evaluate_p8_evidence_retrieval(worked_examples_path: Optional[Path]=None, out_metrics_path: Optional[Path]=None, out_spot_check_csv: Optional[Path]=None, top_k: int=2) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Validate YAML cards (`<= 40`-word paraphrase, source citation, `verified_by`). 2. Build query from top-8 SHAP drivers + clinical synonyms. 3. Score cards using `BM25Okapi` + `TfidfVectorizer` cosine + exact `linked_features` fallback.
- **Configuration Keys & Defaults:** `src/cdss/evidence/kb/*.yaml` (9 active cards + 3 Pakistan `TODO-VERIFY` stubs); `include_stubs=False` default for UI.
- **Edge Cases & Failure Modes:** Unopened local protocols stay marked `TODO-VERIFY`; zero-token driver fallback matches `linked_features` directly.
- **Leakage, Privacy & Safety Considerations:** 100% offline with zero network downloads; every displayed claim shows `pending clinician review` badge until signed off.
- **Tests Covering It:** `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`, `test_p8_p9_governance.py::test_p8_deterministic_retrieval_synonym_fallback_and_eval`, `test_p8_p9_governance.py::test_p9_canonical_audit_ledger_and_tamper_detection`, `test_p8_p9_governance.py::test_p9_killswitch_ood_hash_and_feature_flags`, `test_p8_p9_governance.py::test_p9_aspect_decorators_gate_redaction_role_and_audit`, `test_p8_p9_governance.py::test_p9_model_cards_care_labels_checklists_fault_tree_and_proxies`
- **Worked Example (Executed Code Output):** Call: `KBEvidenceRetriever(include_stubs=False).retrieve_for_top_drivers([{"feature":"serum_creatinine"}], "Chronic Kidney Disease", top_k=2)` → Output: `[{"id": "EV-CKD-01", "review_status": "pending clinician review"}, {"id": "EV-HF-02", "review_status": "pending clinician review"}]`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.evidence.retriever` (`src/cdss/evidence/retriever.py`)

- **Purpose & Why It Exists:** Offline hybrid BM25 + TF-IDF + exact-match KB evidence retriever (`cdss.evidence.retriever`, L5, P8). — §6 P8 (`D-007`, `L5`): offline deterministic guideline card validation, hybrid BM25 + TF-IDF retrieval over top SHAP drivers, and blank-supervisor spot-check export.
- **Position in the Pipeline:** Upstream imports ← `cdss.evidence.cards` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `class KBEvidenceRetriever`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Validate YAML cards (`<= 40`-word paraphrase, source citation, `verified_by`). 2. Build query from top-8 SHAP drivers + clinical synonyms. 3. Score cards using `BM25Okapi` + `TfidfVectorizer` cosine + exact `linked_features` fallback.
- **Configuration Keys & Defaults:** `src/cdss/evidence/kb/*.yaml` (9 active cards + 3 Pakistan `TODO-VERIFY` stubs); `include_stubs=False` default for UI.
- **Edge Cases & Failure Modes:** Unopened local protocols stay marked `TODO-VERIFY`; zero-token driver fallback matches `linked_features` directly.
- **Leakage, Privacy & Safety Considerations:** 100% offline with zero network downloads; every displayed claim shows `pending clinician review` badge until signed off.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`
- **Worked Example (Executed Code Output):** Call: `KBEvidenceRetriever(include_stubs=False).retrieve_for_top_drivers([{"feature":"serum_creatinine"}], "Chronic Kidney Disease", top_k=2)` → Output: `[{"id": "EV-CKD-01", "review_status": "pending clinician review"}, {"id": "EV-HF-02", "review_status": "pending clinician review"}]`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.agreement` (`src/cdss/explain/agreement.py`)

- **Purpose & Why It Exists:** Inter-explainer rank and top-k overlap agreement (`cdss.explain.agreement`, L2, §4, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `compute_explainer_agreement(attr_a: np.ndarray, attr_b: np.ndarray, top_k: int=3) -> Dict[str, float]`; `compute_tri_explainer_agreement(shap_mat: np.ndarray, lime_mat: np.ndarray, ebm_mat: np.ndarray, top_k: int=3) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.ebm_native` (`src/cdss/explain/ebm_native.py`)

- **Purpose & Why It Exists:** Glassbox Explainable Boosting Machine (EBM) native builder & ranker (`cdss.explain.ebm_native`, L2, §4, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← `cdss.models.baselines` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `fit_labeled_ebm(X_train: np.ndarray, y_train: np.ndarray, feature_names: List[str]) -> ExplainableBoostingClassifier`; `extract_ebm_global_and_local(ebm: ExplainableBoostingClassifier, X_eval: np.ndarray, feature_names: Sequence[str]) -> Tuple[Dict[str, float], np.ndarray]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.faithfulness` (`src/cdss/explain/faithfulness.py`)

- **Purpose & Why It Exists:** Quantitative attribution faithfulness evaluation (`cdss.explain.faithfulness`, L2, §4, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `top_k_attribution_faithfulness(predict_proba_fn: Callable[[np.ndarray], np.ndarray], x_instance: np.ndarray, baseline_vector: np.ndarray, shap_values: np.ndarray, k: int=3) -> float`; `evaluate_deletion_insertion_curves(predict_proba_fn: Callable[[np.ndarray], np.ndarray], X_eval: np.ndarray, baseline_vector: np.ndarray, shap_matrix: np.ndarray, n_random_orders: int=5, seed: int=42) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.lime_engine` (`src/cdss/explain/lime_engine.py`)

- **Purpose & Why It Exists:** Offline LIME & 20-repeat sampling stability cross-check (`cdss.explain.lime_engine`, L2, §4, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `explain_instance_lime_with_stability(predict_proba_fn: Callable[[np.ndarray], np.ndarray], X_train: np.ndarray, x_instance: np.ndarray, feature_names: Sequence[str], num_samples: int=1500, n_repeats: int=20, seed: int=42) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.narrative` (`src/cdss/explain/narrative.py`)

- **Purpose & Why It Exists:** Deterministic EN/UR narrative generator & 3 role-projected views (`cdss.explain.narrative`, L7, §9, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `generate_bilingual_narrative(top_k_rows: Sequence[Dict[str, Any]], prob: float, cluster_warnings: Optional[Sequence[str]]=None, feature_labels_en: Optional[Dict[str, str]]=None, feature_labels_ur: Optional[Dict[str, str]]=None) -> Dict[str, Any]`; `build_three_role_views(*, prob: float, risk_band_key: str, risk_band_label: str, top_k_table: Sequence[Dict[str, Any]], narrative_bilingual: Dict[str, Any], surrogate_rule: Dict[str, Any], expectation_concordance_pct: float, model_version: str, model_family: str, config_sha256: str, data_sha256: str, shap_additivity_error: float) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p11_streamlit_app.py::test_fhir_r4_risk_assessment_and_bundle_structure`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.p7_runner` (`src/cdss/explain/p7_runner.py`)

- **Purpose & Why It Exists:** P7 Complete Explainability Audit Orchestrator & GATE G5 Worked Examples (`cdss.explain.p7_runner`, §6 P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.data.registry`, `cdss.eval.latency`, `cdss.explain.agreement`, `cdss.explain.ebm_native`, `cdss.explain.faithfulness` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `run_p7_explainability_suite(keys: tuple[str, ...]=CANONICAL_KEYS, out_metrics_dir: Optional[Path]=None, out_figures_dir: Optional[Path]=None, lime_repeats: int=20, latency_patients: int=1000, seed: Optional[int]=None) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`, `test_p7_explainability.py::test_p7_lime_repeat_stability_ebm_and_tri_agreement`, `test_p7_explainability.py::test_p7_clinical_expectation_concordance_preserves_disagreements`, `test_p7_explainability.py::test_p7_surrogate_depth_cap_completeness_consistency_and_faithfulness`, `test_p7_explainability.py::test_p7_stability_sparsity_bilingual_narratives_and_roles`, `test_p7_explainability.py::test_p7_single_patient_latency_benchmark_structure`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.sanity` (`src/cdss/explain/sanity.py`)

- **Purpose & Why It Exists:** Clinical expectation direction sanity & concordance auditor (`cdss.explain.sanity`, §2.1 #2, §6 P7.6, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `evaluate_expectation_concordance(fitted_clf: Any, X_trans: np.ndarray, feature_names: Sequence[str], expectations: Sequence[ClinicalExpectation]) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.shap_engine` (`src/cdss/explain/shap_engine.py`)

- **Purpose & Why It Exists:** Deterministic TreeSHAP attribution engine with log-odds/probability dual output & cluster alerts (`cdss.explain.shap_engine`, L2, §4, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← `cdss.data.schema` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `compute_correlation_clusters(X_data: Any, feature_names: Sequence[str], threshold: float=0.8) -> Tuple[List[List[str]], Dict[str, int]]`; `aggregate_cluster_shap(shap_vec: np.ndarray, feature_names: Sequence[str], clusters: Sequence[Sequence[str]]) -> List[Dict[str, Any]]`; `compute_treeshap_dual(clf: Any, X_eval: np.ndarray, feature_names: Sequence[str], background_data: Optional[np.ndarray]=None, feature_specs: Optional[Sequence[FeatureSpec]]=None, correlation_threshold: float=0.8) -> Dict[str, Any]`; `format_local_top_k_table(x_row: np.ndarray, logodds_row: np.ndarray, prob_delta_row: np.ndarray, feature_names: Sequence[str], unit_map: Optional[Dict[str, str]]=None, clusters: Optional[Sequence[Sequence[str]]]=None, feat_to_cluster: Optional[Dict[str, int]]=None, top_k: int=5) -> Dict[str, Any]`; `save_p7_global_shap_plots(clf: Any, X_eval: np.ndarray, feature_names: Sequence[str], disease_key: str, out_dir: Path, X_display: Optional[np.ndarray]=None) -> Dict[str, Path]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.sparsity` (`src/cdss/explain/sparsity.py`)

- **Purpose & Why It Exists:** Explanation sparsity & 80%-SHAP-mass driver count index (`cdss.explain.sparsity`, L2, §4, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `top_k_attribution_concentration(shap_values: np.ndarray, k: int=3) -> float`; `compute_sparsity_index_80(shap_values: np.ndarray, mass_target: float=0.8) -> int`; `summarize_sparsity_distribution(shap_matrix: np.ndarray, mass_target: float=0.8) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.stability` (`src/cdss/explain/stability.py`)

- **Purpose & Why It Exists:** Physiologic-bounded Gaussian-noise & binary-flip explanation stability (`cdss.explain.stability`, L8, §4, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← `cdss.data.schema` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `evaluate_physiologic_perturbation_stability(predict_proba_fn: Callable[[np.ndarray], np.ndarray], explain_fn: Callable[[np.ndarray], np.ndarray], X_eval: np.ndarray, X_train_ref: np.ndarray, feature_names: Sequence[str], feature_specs: Optional[Sequence[FeatureSpec]]=None, noise_frac: float=0.05, binary_flip_prob: float=0.02, n_repeats: int=10, seed: int=42) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.explain.surrogate_rules` (`src/cdss/explain/surrogate_rules.py`)

- **Purpose & Why It Exists:** Scoped formal surrogate rule tree extraction & verification (`cdss.explain.surrogate_rules`, L6, §4, P7). — §6 P7 (`D-002`, `D-012`, `D-020`, `L2`, `L6`): deterministic TreeSHAP attributions, LIME/EBM cross-checks, correlated-cluster grouping, CART surrogate verification, faithfulness, perturbation stability, sparsity, EN/UR templates.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `verify_surrogate_rules_p7(X_train: np.ndarray, y_teacher_prob_train: np.ndarray, X_eval: np.ndarray, y_teacher_prob_eval: np.ndarray, feature_names: Sequence[str], max_depth: int=4, min_samples_leaf: int=10, seed: int=42) -> Tuple[DecisionTreeClassifier, List[Dict[str, Any]], Dict[str, Any]]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. TreeSHAP checks local additivity `sum(phi_i) + base = f(x)` (`tol <= 1e-6`). 2. Group correlated features (`|rho| > 0.80`). 3. Distil depth `<= 4` CART surrogate and verify completeness/consistency. 4. Compute deletion/insertion AUC, noise stability, 80%-mass Sparsity Index, and deterministic EN/UR templates.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `shap.feature_perturbation=tree_path_dependent`, `performance.max_inference_latency_ms_per_patient=50.0`.
- **Edge Cases & Failure Modes:** Exact split-threshold ULP tie under interventional SHAP on 1/120 synthetic ED rows documented transparently; unscaled clinical space prevents z-scored CART rules.
- **Leakage, Privacy & Safety Considerations:** No LLM text generation; Patient view redacts hashes/logits; clinical-expectation disagreements are flagged `REVIEW_NEEDED`, never hidden.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters`
- **Worked Example (Executed Code Output):** Call: `generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)` → Output: `{"en": "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution).", "ur_len_chars": 89}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.features.clinical_derived` (`src/cdss/features/clinical_derived.py`)

- **Purpose & Why It Exists:** Stateless clinically derived physiological & renal biomarkers (`cdss.features.clinical_derived`, §2.1, §3.3, §4, P4). — §6 P4 (`D-017`, `L3`, `L4`): strictly train-fold-fitted preprocessing pipelines preventing leakage across CV splits.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `compute_ckd_epi_2021_egfr(creatinine_mg_dl: float, age_years: float, sex: Optional[str]) -> float`; `compute_shock_index(hr_bpm: float, sbp_mmhg: float) -> float`; `compute_pulse_pressure(sbp_mmhg: float, dbp_mmhg: float) -> float`; `compute_mean_arterial_pressure(sbp_mmhg: float, dbp_mmhg: float) -> float`; `compute_bun_creatinine_ratio(bun_mg_dl: float, creatinine_mg_dl: float) -> float`; `compute_who_anaemia_flag(hb_g_dl: float, sex: Optional[str]) -> int`; `class ClinicalDerivedTransformer`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. `FoldMissingnessIndicator` adds `<col>_was_missing` if train null rate exceeds threshold. 2. `IQRWinsorizer` clips `[Q1 - k*IQR, Q3 + k*IQR]` (`k=1.5`) except clinically extreme markers (`creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`). 3. Median/mode imputation or native `NaN`. 4. Guarded `ClinicalDerivedTransformer` (e.g., CKD-EPI 2021 only when `sex` exists).
- **Configuration Keys & Defaults:** `configs/global.yaml`: `missingness.low_missingness_threshold`, `outliers.iqr_k=1.5`. Chosen per `Li 2025` & clinical spike preservation.
- **Edge Cases & Failure Modes:** All-NaN train columns, zero-IQR constant features, and missing `sex` (CKD) safely omit invalid formulas (`TODO-VERIFY` CKD `bu` units).
- **Leakage, Privacy & Safety Considerations:** All fitted statistics (`Q1`, `Q3`, medians, vocabularies) depend strictly on training folds (`P4.5` contamination tested).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `IQRWinsorizer(k=1.5).fit_transform(pd.DataFrame({"bp":[1,2,2.1,2.2,2.3,100]}))` → Output: `[1.65, 2.0, 2.1, 2.2, 2.3, 2.65]`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.features.missingness` (`src/cdss/features/missingness.py`)

- **Purpose & Why It Exists:** Train-fold missingness filter & missingness-indicator utilities (`cdss.features.missingness`, L3, §4, P4). — §6 P4 (`D-017`, `L3`, `L4`): strictly train-fold-fitted preprocessing pipelines preventing leakage across CV splits.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `class FoldMissingnessIndicator`; `class LiLowMissingnessFilter`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. `FoldMissingnessIndicator` adds `<col>_was_missing` if train null rate exceeds threshold. 2. `IQRWinsorizer` clips `[Q1 - k*IQR, Q3 + k*IQR]` (`k=1.5`) except clinically extreme markers (`creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`). 3. Median/mode imputation or native `NaN`. 4. Guarded `ClinicalDerivedTransformer` (e.g., CKD-EPI 2021 only when `sex` exists).
- **Configuration Keys & Defaults:** `configs/global.yaml`: `missingness.low_missingness_threshold`, `outliers.iqr_k=1.5`. Chosen per `Li 2025` & clinical spike preservation.
- **Edge Cases & Failure Modes:** All-NaN train columns, zero-IQR constant features, and missing `sex` (CKD) safely omit invalid formulas (`TODO-VERIFY` CKD `bu` units).
- **Leakage, Privacy & Safety Considerations:** All fitted statistics (`Q1`, `Q3`, medians, vocabularies) depend strictly on training folds (`P4.5` contamination tested).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `IQRWinsorizer(k=1.5).fit_transform(pd.DataFrame({"bp":[1,2,2.1,2.2,2.3,100]}))` → Output: `[1.65, 2.0, 2.1, 2.2, 2.3, 2.65]`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.features.outliers` (`src/cdss/features/outliers.py`)

- **Purpose & Why It Exists:** Physiological plausibility & fold-fitted winsorizers (`cdss.features.outliers`, §3.4, §4, P4). — §6 P4 (`D-017`, `L3`, `L4`): strictly train-fold-fitted preprocessing pipelines preventing leakage across CV splits.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `class FoldQuantileWinsorizer`; `class IQRWinsorizer`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. `FoldMissingnessIndicator` adds `<col>_was_missing` if train null rate exceeds threshold. 2. `IQRWinsorizer` clips `[Q1 - k*IQR, Q3 + k*IQR]` (`k=1.5`) except clinically extreme markers (`creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`). 3. Median/mode imputation or native `NaN`. 4. Guarded `ClinicalDerivedTransformer` (e.g., CKD-EPI 2021 only when `sex` exists).
- **Configuration Keys & Defaults:** `configs/global.yaml`: `missingness.low_missingness_threshold`, `outliers.iqr_k=1.5`. Chosen per `Li 2025` & clinical spike preservation.
- **Edge Cases & Failure Modes:** All-NaN train columns, zero-IQR constant features, and missing `sex` (CKD) safely omit invalid formulas (`TODO-VERIFY` CKD `bu` units).
- **Leakage, Privacy & Safety Considerations:** All fitted statistics (`Q1`, `Q3`, medians, vocabularies) depend strictly on training folds (`P4.5` contamination tested).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `IQRWinsorizer(k=1.5).fit_transform(pd.DataFrame({"bp":[1,2,2.1,2.2,2.3,100]}))` → Output: `[1.65, 2.0, 2.1, 2.2, 2.3, 2.65]`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.features.pipelines` (`src/cdss/features/pipelines.py`)

- **Purpose & Why It Exists:** Leak-free sklearn Pipeline/ColumnTransformer builder (`cdss.features.pipelines`, Operating Rule #3, §4, P4). — §6 P4 (`D-017`, `L3`, `L4`): strictly train-fold-fitted preprocessing pipelines preventing leakage across CV splits.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.data.schema`, `cdss.features.clinical_derived`, `cdss.features.missingness`, `cdss.features.outliers`, `cdss.features.selection` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `class DataFrameImputer`; `class DataFrameScaler`; `build_feature_pipeline(dataset_key: str, estimator: Optional[Any]=None, feature_specs: Optional[Sequence[FeatureSpec]]=None, *, add_indicators: Optional[bool]=None, indicator_threshold: Optional[float]=None, low_missing_filter: Optional[bool]=None, max_missing_fraction: Optional[float]=None, winsorize: bool=True, winsor_k: Optional[float]=None, impute_mode: str='median', add_clinical_derived: Optional[bool]=None, selection_method: Optional[str]=None, selection_top_k: Optional[int]=None, scale_numeric: bool=False) -> Pipeline`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. `FoldMissingnessIndicator` adds `<col>_was_missing` if train null rate exceeds threshold. 2. `IQRWinsorizer` clips `[Q1 - k*IQR, Q3 + k*IQR]` (`k=1.5`) except clinically extreme markers (`creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`). 3. Median/mode imputation or native `NaN`. 4. Guarded `ClinicalDerivedTransformer` (e.g., CKD-EPI 2021 only when `sex` exists).
- **Configuration Keys & Defaults:** `configs/global.yaml`: `missingness.low_missingness_threshold`, `outliers.iqr_k=1.5`. Chosen per `Li 2025` & clinical spike preservation.
- **Edge Cases & Failure Modes:** All-NaN train columns, zero-IQR constant features, and missing `sex` (CKD) safely omit invalid formulas (`TODO-VERIFY` CKD `bu` units).
- **Leakage, Privacy & Safety Considerations:** All fitted statistics (`Q1`, `Q3`, medians, vocabularies) depend strictly on training folds (`P4.5` contamination tested).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `IQRWinsorizer(k=1.5).fit_transform(pd.DataFrame({"bp":[1,2,2.1,2.2,2.3,100]}))` → Output: `[1.65, 2.0, 2.1, 2.2, 2.3, 2.65]`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.features.selection` (`src/cdss/features/selection.py`)

- **Purpose & Why It Exists:** Fold-safe variance/collinearity inspection & filter feature selection (`cdss.features.selection`, L2, §4, P4). — §6 P4 (`D-017`, `L3`, `L4`): strictly train-fold-fitted preprocessing pipelines preventing leakage across CV splits.
- **Position in the Pipeline:** Upstream imports ← `cdss.seeds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `find_high_spearman_pairs(df_train: pd.DataFrame, threshold: float=0.65) -> List[Dict[str, object]]`; `class FilterFeatureSelector`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. `FoldMissingnessIndicator` adds `<col>_was_missing` if train null rate exceeds threshold. 2. `IQRWinsorizer` clips `[Q1 - k*IQR, Q3 + k*IQR]` (`k=1.5`) except clinically extreme markers (`creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`). 3. Median/mode imputation or native `NaN`. 4. Guarded `ClinicalDerivedTransformer` (e.g., CKD-EPI 2021 only when `sex` exists).
- **Configuration Keys & Defaults:** `configs/global.yaml`: `missingness.low_missingness_threshold`, `outliers.iqr_k=1.5`. Chosen per `Li 2025` & clinical spike preservation.
- **Edge Cases & Failure Modes:** All-NaN train columns, zero-IQR constant features, and missing `sex` (CKD) safely omit invalid formulas (`TODO-VERIFY` CKD `bu` units).
- **Leakage, Privacy & Safety Considerations:** All fitted statistics (`Q1`, `Q3`, medians, vocabularies) depend strictly on training folds (`P4.5` contamination tested).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `IQRWinsorizer(k=1.5).fit_transform(pd.DataFrame({"bp":[1,2,2.1,2.2,2.3,100]}))` → Output: `[1.65, 2.0, 2.1, 2.2, 2.3, 2.65]`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.features.text_cc` (`src/cdss/features/text_cc.py`)

- **Purpose & Why It Exists:** Deterministic ED chief-complaint text normalization & train-fold vocabulary (`cdss.features.text_cc`, §3.4, §4). — §6 P4 (`D-017`, `L3`, `L4`): strictly train-fold-fitted preprocessing pipelines preventing leakage across CV splits.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** Internal helpers / re-exports (see Appendix A). Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. `FoldMissingnessIndicator` adds `<col>_was_missing` if train null rate exceeds threshold. 2. `IQRWinsorizer` clips `[Q1 - k*IQR, Q3 + k*IQR]` (`k=1.5`) except clinically extreme markers (`creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`). 3. Median/mode imputation or native `NaN`. 4. Guarded `ClinicalDerivedTransformer` (e.g., CKD-EPI 2021 only when `sex` exists).
- **Configuration Keys & Defaults:** `configs/global.yaml`: `missingness.low_missingness_threshold`, `outliers.iqr_k=1.5`. Chosen per `Li 2025` & clinical spike preservation.
- **Edge Cases & Failure Modes:** All-NaN train columns, zero-IQR constant features, and missing `sex` (CKD) safely omit invalid formulas (`TODO-VERIFY` CKD `bu` units).
- **Leakage, Privacy & Safety Considerations:** All fitted statistics (`Q1`, `Q3`, medians, vocabularies) depend strictly on training folds (`P4.5` contamination tested).
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `IQRWinsorizer(k=1.5).fit_transform(pd.DataFrame({"bp":[1,2,2.1,2.2,2.3,100]}))` → Output: `[1.65, 2.0, 2.1, 2.2, 2.3, 2.65]`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.governance.audit_checklist` (`src/cdss/governance/audit_checklist.py`)

- **Purpose & Why It Exists:** FIXAIH & Schwarz-inspired 3-family ML self-audit checklists (`cdss.governance.audit_checklist`, L8, L9, P9). — §6 P9 (`D-013`, `D-014`, `L7`, `L8`, `L9`): GORE requirements, cross-cutting aspect decorators, SHA-256 hash-chained audit ledger, OOD/hash/flag kill-switch, dynamic Model Cards & AI Care Labels, adapted Schwarz & FIXAIH checklists, and Fault-Tree diagram.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `evaluate_fixaih_checklist() -> List[Dict[str, str]]`; `build_schwarz_inspired_self_audit() -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Canonical JSON serialization + hash chain `hash_i = SHA256(hash_{i-1} || canonical_json(record))`. 2. `verify_chain()` recomputes every link and flags tampering. 3. Kill-switch checks feature flag, compliance gate, model hash, and OOD (`Mahalanobis` + `IsolationForest`).
- **Configuration Keys & Defaults:** `configs/global.yaml`: module enable flags, OOD thresholds, and §9 mandatory fallback string.
- **Edge Cases & Failure Modes:** Tampered JSONL line fails `verify_chain()`; missing/corrupt model bundle or failed compliance gate triggers exact safe-fallback string.
- **Leakage, Privacy & Safety Considerations:** PII fields stripped prior to hash-chain storage; Patient role blocked from Developer/Auditor hashes and raw audit entries.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`
- **Worked Example (Executed Code Output):** Call: `CanonicalAuditLedger.append_event(...); verify_chain()` → Output: `{"valid": true, "total_records": 1, "chain_tip": "696000505e55bc8af25d756368f113ce1beec01ce64de5a67a3d6f639fd05c6e"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.governance.audit_log` (`src/cdss/governance/audit_log.py`)

- **Purpose & Why It Exists:** Append-only cryptographic hash-chained JSONL ledger (`cdss.governance.audit_log`, §6 P9, §4). — §6 P9 (`D-013`, `D-014`, `L7`, `L8`, `L9`): GORE requirements, cross-cutting aspect decorators, SHA-256 hash-chained audit ledger, OOD/hash/flag kill-switch, dynamic Model Cards & AI Care Labels, adapted Schwarz & FIXAIH checklists, and Fault-Tree diagram.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `canonical_json(record: Dict[str, Any]) -> str`; `build_non_identifying_snapshot(raw_inputs: Dict[str, Any], allowed_fields: Optional[Sequence[str]]=None, max_fields: Optional[int]=None) -> Dict[str, Any]`; `class CanonicalAuditLedger`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Canonical JSON serialization + hash chain `hash_i = SHA256(hash_{i-1} || canonical_json(record))`. 2. `verify_chain()` recomputes every link and flags tampering. 3. Kill-switch checks feature flag, compliance gate, model hash, and OOD (`Mahalanobis` + `IsolationForest`).
- **Configuration Keys & Defaults:** `configs/global.yaml`: module enable flags, OOD thresholds, and §9 mandatory fallback string.
- **Edge Cases & Failure Modes:** Tampered JSONL line fails `verify_chain()`; missing/corrupt model bundle or failed compliance gate triggers exact safe-fallback string.
- **Leakage, Privacy & Safety Considerations:** PII fields stripped prior to hash-chain storage; Patient role blocked from Developer/Auditor hashes and raw audit entries.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`
- **Worked Example (Executed Code Output):** Call: `CanonicalAuditLedger.append_event(...); verify_chain()` → Output: `{"valid": true, "total_records": 1, "chain_tip": "696000505e55bc8af25d756368f113ce1beec01ce64de5a67a3d6f639fd05c6e"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.governance.care_label` (`src/cdss/governance/care_label.py`)

- **Purpose & Why It Exists:** Plain-language per-module AI Care Label generator (`cdss.governance.care_label`, L8, P9). — §6 P9 (`D-013`, `D-014`, `L7`, `L8`, `L9`): GORE requirements, cross-cutting aspect decorators, SHA-256 hash-chained audit ledger, OOD/hash/flag kill-switch, dynamic Model Cards & AI Care Labels, adapted Schwarz & FIXAIH checklists, and Fault-Tree diagram.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.governance.model_card` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `generate_per_module_ai_care_labels(out_dir: Optional[Path]=None) -> Dict[str, Any]`; `export_ai_care_labels_markdown(labels: Dict[str, Any], out_path: Path) -> Path`; `get_ai_care_label(disease_id: str, selected_family: str, is_synthetic: bool=False) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Canonical JSON serialization + hash chain `hash_i = SHA256(hash_{i-1} || canonical_json(record))`. 2. `verify_chain()` recomputes every link and flags tampering. 3. Kill-switch checks feature flag, compliance gate, model hash, and OOD (`Mahalanobis` + `IsolationForest`).
- **Configuration Keys & Defaults:** `configs/global.yaml`: module enable flags, OOD thresholds, and §9 mandatory fallback string.
- **Edge Cases & Failure Modes:** Tampered JSONL line fails `verify_chain()`; missing/corrupt model bundle or failed compliance gate triggers exact safe-fallback string.
- **Leakage, Privacy & Safety Considerations:** PII fields stripped prior to hash-chain storage; Patient role blocked from Developer/Auditor hashes and raw audit entries.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`
- **Worked Example (Executed Code Output):** Call: `CanonicalAuditLedger.append_event(...); verify_chain()` → Output: `{"valid": true, "total_records": 1, "chain_tip": "696000505e55bc8af25d756368f113ce1beec01ce64de5a67a3d6f639fd05c6e"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.governance.fault_tree` (`src/cdss/governance/fault_tree.py`)

- **Purpose & Why It Exists:** Fault Tree Analysis (FTA) hazard registry & PNG renderer (`cdss.governance.fault_tree`, L7, L8, P9). — §6 P9 (`D-013`, `D-014`, `L7`, `L8`, `L9`): GORE requirements, cross-cutting aspect decorators, SHA-256 hash-chained audit ledger, OOD/hash/flag kill-switch, dynamic Model Cards & AI Care Labels, adapted Schwarz & FIXAIH checklists, and Fault-Tree diagram.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `render_fault_tree_png(out_path: Optional[Path]=None) -> Path`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Canonical JSON serialization + hash chain `hash_i = SHA256(hash_{i-1} || canonical_json(record))`. 2. `verify_chain()` recomputes every link and flags tampering. 3. Kill-switch checks feature flag, compliance gate, model hash, and OOD (`Mahalanobis` + `IsolationForest`).
- **Configuration Keys & Defaults:** `configs/global.yaml`: module enable flags, OOD thresholds, and §9 mandatory fallback string.
- **Edge Cases & Failure Modes:** Tampered JSONL line fails `verify_chain()`; missing/corrupt model bundle or failed compliance gate triggers exact safe-fallback string.
- **Leakage, Privacy & Safety Considerations:** PII fields stripped prior to hash-chain storage; Patient role blocked from Developer/Auditor hashes and raw audit entries.
- **Tests Covering It:** `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`, `test_p8_p9_governance.py::test_p8_deterministic_retrieval_synonym_fallback_and_eval`, `test_p8_p9_governance.py::test_p9_canonical_audit_ledger_and_tamper_detection`, `test_p8_p9_governance.py::test_p9_killswitch_ood_hash_and_feature_flags`, `test_p8_p9_governance.py::test_p9_aspect_decorators_gate_redaction_role_and_audit`, `test_p8_p9_governance.py::test_p9_model_cards_care_labels_checklists_fault_tree_and_proxies`
- **Worked Example (Executed Code Output):** Call: `CanonicalAuditLedger.append_event(...); verify_chain()` → Output: `{"valid": true, "total_records": 1, "chain_tip": "696000505e55bc8af25d756368f113ce1beec01ce64de5a67a3d6f639fd05c6e"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.governance.killswitch` (`src/cdss/governance/killswitch.py`)

- **Purpose & Why It Exists:** Safety kill-switch, model hash verification & OOD fallback controller (`cdss.governance.killswitch`, L8, P9). — §6 P9 (`D-013`, `D-014`, `L7`, `L8`, `L9`): GORE requirements, cross-cutting aspect decorators, SHA-256 hash-chained audit ledger, OOD/hash/flag kill-switch, dynamic Model Cards & AI Care Labels, adapted Schwarz & FIXAIH checklists, and Fault-Tree diagram.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.data.schema` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `compute_file_sha256(path: Path) -> str`; `class TrainingDistributionGuard`; `class GovernanceKillSwitch`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Canonical JSON serialization + hash chain `hash_i = SHA256(hash_{i-1} || canonical_json(record))`. 2. `verify_chain()` recomputes every link and flags tampering. 3. Kill-switch checks feature flag, compliance gate, model hash, and OOD (`Mahalanobis` + `IsolationForest`).
- **Configuration Keys & Defaults:** `configs/global.yaml`: module enable flags, OOD thresholds, and §9 mandatory fallback string.
- **Edge Cases & Failure Modes:** Tampered JSONL line fails `verify_chain()`; missing/corrupt model bundle or failed compliance gate triggers exact safe-fallback string.
- **Leakage, Privacy & Safety Considerations:** PII fields stripped prior to hash-chain storage; Patient role blocked from Developer/Auditor hashes and raw audit entries.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p11_streamlit_app.py::test_fhir_r4_risk_assessment_and_bundle_structure`
- **Worked Example (Executed Code Output):** Call: `CanonicalAuditLedger.append_event(...); verify_chain()` → Output: `{"valid": true, "total_records": 1, "chain_tip": "696000505e55bc8af25d756368f113ce1beec01ce64de5a67a3d6f639fd05c6e"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.governance.model_card` (`src/cdss/governance/model_card.py`)

- **Purpose & Why It Exists:** Data-driven Model Card generator reading exclusively from executed JSONs (`cdss.governance.model_card`, L8, P9). — §6 P9 (`D-013`, `D-014`, `L7`, `L8`, `L9`): GORE requirements, cross-cutting aspect decorators, SHA-256 hash-chained audit ledger, OOD/hash/flag kill-switch, dynamic Model Cards & AI Care Labels, adapted Schwarz & FIXAIH checklists, and Fault-Tree diagram.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `generate_per_module_model_cards(out_dir: Optional[Path]=None) -> Dict[str, Any]`; `export_model_cards_markdown(cards: Dict[str, Any], out_path: Path) -> Path`; `build_model_card_summary() -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Canonical JSON serialization + hash chain `hash_i = SHA256(hash_{i-1} || canonical_json(record))`. 2. `verify_chain()` recomputes every link and flags tampering. 3. Kill-switch checks feature flag, compliance gate, model hash, and OOD (`Mahalanobis` + `IsolationForest`).
- **Configuration Keys & Defaults:** `configs/global.yaml`: module enable flags, OOD thresholds, and §9 mandatory fallback string.
- **Edge Cases & Failure Modes:** Tampered JSONL line fails `verify_chain()`; missing/corrupt model bundle or failed compliance gate triggers exact safe-fallback string.
- **Leakage, Privacy & Safety Considerations:** PII fields stripped prior to hash-chain storage; Patient role blocked from Developer/Auditor hashes and raw audit entries.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`
- **Worked Example (Executed Code Output):** Call: `CanonicalAuditLedger.append_event(...); verify_chain()` → Output: `{"valid": true, "total_records": 1, "chain_tip": "696000505e55bc8af25d756368f113ce1beec01ce64de5a67a3d6f639fd05c6e"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.governance.p9_runner` (`src/cdss/governance/p9_runner.py`)

- **Purpose & Why It Exists:** Phase P8 & P9 Orchestrator (`cdss.governance.p9_runner`, `GATE G6`). — §6 P9 (`D-013`, `D-014`, `L7`, `L8`, `L9`): GORE requirements, cross-cutting aspect decorators, SHA-256 hash-chained audit ledger, OOD/hash/flag kill-switch, dynamic Model Cards & AI Care Labels, adapted Schwarz & FIXAIH checklists, and Fault-Tree diagram.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.evidence.evaluator`, `cdss.governance.audit_checklist`, `cdss.governance.care_label`, `cdss.governance.fault_tree`, `cdss.governance.model_card` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `run_p8_p9_governance_suite(out_metrics_dir: Optional[Path]=None, out_gov_dir: Optional[Path]=None, out_figures_dir: Optional[Path]=None, out_tables_dir: Optional[Path]=None) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Canonical JSON serialization + hash chain `hash_i = SHA256(hash_{i-1} || canonical_json(record))`. 2. `verify_chain()` recomputes every link and flags tampering. 3. Kill-switch checks feature flag, compliance gate, model hash, and OOD (`Mahalanobis` + `IsolationForest`).
- **Configuration Keys & Defaults:** `configs/global.yaml`: module enable flags, OOD thresholds, and §9 mandatory fallback string.
- **Edge Cases & Failure Modes:** Tampered JSONL line fails `verify_chain()`; missing/corrupt model bundle or failed compliance gate triggers exact safe-fallback string.
- **Leakage, Privacy & Safety Considerations:** PII fields stripped prior to hash-chain storage; Patient role blocked from Developer/Auditor hashes and raw audit entries.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`
- **Worked Example (Executed Code Output):** Call: `CanonicalAuditLedger.append_event(...); verify_chain()` → Output: `{"valid": true, "total_records": 1, "chain_tip": "696000505e55bc8af25d756368f113ce1beec01ce64de5a67a3d6f639fd05c6e"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.governance.requirements` (`src/cdss/governance/requirements.py`)

- **Purpose & Why It Exists:** GORE goal model, aspect decorators & project ER/SR proxies (`cdss.governance.requirements`, L7, P9). — §6 P9 (`D-013`, `D-014`, `L7`, `L8`, `L9`): GORE requirements, cross-cutting aspect decorators, SHA-256 hash-chained audit ledger, OOD/hash/flag kill-switch, dynamic Model Cards & AI Care Labels, adapted Schwarz & FIXAIH checklists, and Fault-Tree diagram.
- **Position in the Pipeline:** Upstream imports ← `cdss.governance.audit_log`, `cdss.governance.killswitch`, `cdss.governance.roles` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `enforce_input_validation_gate(fn: F) -> F`; `enforce_pii_redaction(fn: F) -> F`; `enforce_role_explanation_filter(fn: F) -> F`; `enforce_audit_logging(ledger: CanonicalAuditLedger, module_name: str='heart_failure', model_version: str='v2.5.1', model_hash: str='') -> Callable[[F], F]`; `compute_p9_er_sr_proxies(*, p7_summary: Dict[str, Any], p7_worked: Dict[str, Any], p8_eval: Dict[str, Any], tmp_dir: Path) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Canonical JSON serialization + hash chain `hash_i = SHA256(hash_{i-1} || canonical_json(record))`. 2. `verify_chain()` recomputes every link and flags tampering. 3. Kill-switch checks feature flag, compliance gate, model hash, and OOD (`Mahalanobis` + `IsolationForest`).
- **Configuration Keys & Defaults:** `configs/global.yaml`: module enable flags, OOD thresholds, and §9 mandatory fallback string.
- **Edge Cases & Failure Modes:** Tampered JSONL line fails `verify_chain()`; missing/corrupt model bundle or failed compliance gate triggers exact safe-fallback string.
- **Leakage, Privacy & Safety Considerations:** PII fields stripped prior to hash-chain storage; Patient role blocked from Developer/Auditor hashes and raw audit entries.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags`
- **Worked Example (Executed Code Output):** Call: `CanonicalAuditLedger.append_event(...); verify_chain()` → Output: `{"valid": true, "total_records": 1, "chain_tip": "696000505e55bc8af25d756368f113ce1beec01ce64de5a67a3d6f639fd05c6e"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.governance.roles` (`src/cdss/governance/roles.py`)

- **Purpose & Why It Exists:** Role-based clinical use-cases, PII redaction & view projection (`cdss.governance.roles`, L7, §4, P9). — §6 P9 (`D-013`, `D-014`, `L7`, `L8`, `L9`): GORE requirements, cross-cutting aspect decorators, SHA-256 hash-chained audit ledger, OOD/hash/flag kill-switch, dynamic Model Cards & AI Care Labels, adapted Schwarz & FIXAIH checklists, and Fault-Tree diagram.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `filter_payload_by_role(payload: Dict[str, Any], role: str='clinician') -> Dict[str, Any]`; `list_role_use_cases() -> List[Dict[str, Any]]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Canonical JSON serialization + hash chain `hash_i = SHA256(hash_{i-1} || canonical_json(record))`. 2. `verify_chain()` recomputes every link and flags tampering. 3. Kill-switch checks feature flag, compliance gate, model hash, and OOD (`Mahalanobis` + `IsolationForest`).
- **Configuration Keys & Defaults:** `configs/global.yaml`: module enable flags, OOD thresholds, and §9 mandatory fallback string.
- **Edge Cases & Failure Modes:** Tampered JSONL line fails `verify_chain()`; missing/corrupt model bundle or failed compliance gate triggers exact safe-fallback string.
- **Leakage, Privacy & Safety Considerations:** PII fields stripped prior to hash-chain storage; Patient role blocked from Developer/Auditor hashes and raw audit entries.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `CanonicalAuditLedger.append_event(...); verify_chain()` → Output: `{"valid": true, "total_records": 1, "chain_tip": "696000505e55bc8af25d756368f113ce1beec01ce64de5a67a3d6f639fd05c6e"}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.interop.fhir` (`src/cdss/interop/fhir.py`)

- **Purpose & Why It Exists:** FHIR R4 research RiskAssessment & Bundle serializer + structural validator (`cdss.interop.fhir`, §3.5, P11). — §3.5 & §6 P11 (`D-015`, `D-022`, `L11`): offline HL7 FHIR R4 `RiskAssessment`/`Bundle` serialization, structural validator, and optional reference ICD-10 mappings.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `build_fhir_risk_assessment(*, patient_id: str, diseases: Sequence[Dict[str, Any]], key_inputs: Optional[Sequence[Dict[str, Any]]]=None, top_shap_drivers: Optional[Sequence[Dict[str, Any]]]=None, model_version: str='v2.5.1', disclaimer: str='RESEARCH PROTOTYPE ONLY — NOT A CERTIFIED MEDICAL DEVICE (§9).') -> Dict[str, Any]`; `build_fhir_risk_bundle(patient_id: str, sex: str, diseases: List[Dict[str, Any]], key_inputs: Optional[Sequence[Dict[str, Any]]]=None, top_shap_drivers: Optional[Sequence[Dict[str, Any]]]=None, model_version: str='v2.5.1') -> Dict[str, Any]`; `validate_fhir_risk_assessment_structure(resource: Dict[str, Any]) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Clamp probabilities into `[0.0, 1.0]` as `probabilityDecimal` and map HL7 `qualitativeRisk`. 2. Embed key inputs as contained `Observation` resources referenced via `basis: #obs-N`. 3. Attach `model-version`, `research-disclaimer`, and `top-shap-drivers` extensions. 4. Validate structural invariants offline.
- **Configuration Keys & Defaults:** `configs/canonical_schema.yaml` units; default `model_version='v2.5.1'`.
- **Edge Cases & Failure Modes:** Empty `patient_id` raises `ValueError`; out-of-bounds probabilities clamped safely (`Hypothesis` tested); dangling `#obs-` refs flagged invalid.
- **Leakage, Privacy & Safety Considerations:** De-identified bundle tagged `NOT-A-MEDICAL-DEVICE`; official HL7 JSON Schema validation marked `TODO-VERIFY` offline.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p11_streamlit_app.py::test_fhir_r4_risk_assessment_and_bundle_structure`
- **Worked Example (Executed Code Output):** Call: `validate_fhir_risk_assessment_structure(build_fhir_risk_assessment(...))` → Output: `{"probabilityDecimal": 0.624, "valid_structure": true, "icd10_sample": {"chronic_kidney_disease": "N18.9", "early_stage_diabetes": "E11.9"}}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.interop.icd10` (`src/cdss/interop/icd10.py`)

- **Purpose & Why It Exists:** Reference ICD-10 mapping lookup for multimorbidity panels (`cdss.interop.icd10`, L11, §3.5, §4). — §3.5 & §6 P11 (`D-015`, `D-022`, `L11`): offline HL7 FHIR R4 `RiskAssessment`/`Bundle` serialization, structural validator, and optional reference ICD-10 mappings.
- **Position in the Pipeline:** Upstream imports ← `cdss.data.registry` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `get_reference_icd10_map() -> Dict[str, str]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Clamp probabilities into `[0.0, 1.0]` as `probabilityDecimal` and map HL7 `qualitativeRisk`. 2. Embed key inputs as contained `Observation` resources referenced via `basis: #obs-N`. 3. Attach `model-version`, `research-disclaimer`, and `top-shap-drivers` extensions. 4. Validate structural invariants offline.
- **Configuration Keys & Defaults:** `configs/canonical_schema.yaml` units; default `model_version='v2.5.1'`.
- **Edge Cases & Failure Modes:** Empty `patient_id` raises `ValueError`; out-of-bounds probabilities clamped safely (`Hypothesis` tested); dangling `#obs-` refs flagged invalid.
- **Leakage, Privacy & Safety Considerations:** De-identified bundle tagged `NOT-A-MEDICAL-DEVICE`; official HL7 JSON Schema validation marked `TODO-VERIFY` offline.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `validate_fhir_risk_assessment_structure(build_fhir_risk_assessment(...))` → Output: `{"probabilityDecimal": 0.624, "valid_structure": true, "icd10_sample": {"chronic_kidney_disease": "N18.9", "early_stage_diabetes": "E11.9"}}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.logging_utils` (`src/cdss/logging_utils.py`)

- **Purpose & Why It Exists:** Privacy-safe structured logging helper (§4 & Operating Rule #10). — §6 P0 core foundation (`D-016`): Pydantic YAML config validation, deterministic seeding, zero-PII JSON logging, and CLI dispatch.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `get_cdss_logger(name: str='cdss', level: int=logging.INFO) -> logging.Logger`; `log_safe_event(logger: logging.Logger, message: str, payload: Dict[str, Any]) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load YAML via `yaml.safe_load` and validate types/bounds with Pydantic. 2. Seed Python `random`, NumPy, and tree estimators identically (`seed=42`). 3. Strip row values before structured JSON logging.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `reproducibility.seed=42`, `performance.max_inference_latency_ms_per_patient=50.0` (chosen for interactive BHU CPU laptops).
- **Edge Cases & Failure Modes:** Missing YAML raises `FileNotFoundError`; negative seed raises `ValueError`; `--dry-run` avoids heavy pipeline jobs.
- **Leakage, Privacy & Safety Considerations:** Zero row-level PHI/PII is emitted to logs; no hardcoded paths or magic numbers.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `load_validated_global_config().reproducibility.seed` → Output: `{"seed": 42, "latency_budget_ms": 50.0, "risk_bands_keys": ["low_max", "moderate_max", "high_max"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.models.baselines` (`src/cdss/models/baselines.py`)

- **Purpose & Why It Exists:** CPU-only baseline estimator builders configured from `configs/models/*.yaml` (`cdss.models.baselines`, L1, §4, P5). — §6 P5 (`D-018`, `L1`, `L4`): multi-seed CV modelling, TPE Optuna `log_loss` tuning, inner-CV Platt calibration, Bayes prior-shift adjustment, 3 operating points, and reproducible versioned bundles.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.seeds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `class HFParsimonyBaseline`; `build_baseline_estimator(model_key: str, seed_override: Optional[int]=None) -> Any`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Train `dummy`, `hf_parsimony`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`, `xgb`, `catboost`, `mlp`. 2. Tune via Optuna `TPESampler` minimizing inner-CV log-loss (`-mean(y*log(p)+(1-y)*log(1-p))`). 3. Calibrate via Platt sigmoid (`n < 1000`); Bayes prior-shift: `logit(p_adj) = logit(p) + ln(pi_t/(1-pi_t)) - ln(pi_tr/(1-pi_tr))`. 4. Select simplest model within 1 SE of best mean log-loss.
- **Configuration Keys & Defaults:** `configs/models/*.yaml` & `configs/global.yaml`: `seeds=[42,101,202,303,404]`, `calibration=sigmoid`, `min_isotonic_samples=1000`.
- **Edge Cases & Failure Modes:** Small sample `n < 1000` blocks isotonic overfitting unless explicitly overridden in P6 ablation; single-class folds fail fast.
- **Leakage, Privacy & Safety Considerations:** No default SMOTE (calibration cost demonstrated in P6); deployment bundles persist SHA-256 data hashes and git provenance.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `adjust_probability_prior_shift(0.50, 0.6154, 0.10); assign_risk_band(0.62)` → Output: `{"shifted_prob": 0.0649, "band_at_0_62": ["high", "High Risk (>= 0.50)"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.models.bundle` (`src/cdss/models/bundle.py`)

- **Purpose & Why It Exists:** Versioned model artifact & DiseaseModule directory bundler (`cdss.models.bundle`, §2.2, §4, P5). — §6 P5 (`D-018`, `L1`, `L4`): multi-seed CV modelling, TPE Optuna `log_loss` tuning, inner-CV Platt calibration, Bayes prior-shift adjustment, 3 operating points, and reproducible versioned bundles.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.data.schema` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `get_git_commit_short(root_dir: Path=PROJECT_ROOT) -> str`; `compute_config_hash(configs_dir: Path=CONFIGS_DIR) -> str`; `collect_library_versions() -> Dict[str, str]`; `save_versioned_p5_bundle(disease_key: str, version: str, fitted_bundle_model: Any, thresholds: Dict[str, Any], shap_background: np.ndarray, feature_specs: Sequence[FeatureSpec], card_metadata: Dict[str, Any], metrics: Dict[str, Any], data_hash: str, root_dir: Path=PROJECT_ROOT) -> Path`; `load_versioned_artifact_dir(disease_key: str, version: str='v2.5.0', root_dir: Path=PROJECT_ROOT) -> Tuple[Any, Dict[str, Any], Dict[str, Any], str]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Train `dummy`, `hf_parsimony`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`, `xgb`, `catboost`, `mlp`. 2. Tune via Optuna `TPESampler` minimizing inner-CV log-loss (`-mean(y*log(p)+(1-y)*log(1-p))`). 3. Calibrate via Platt sigmoid (`n < 1000`); Bayes prior-shift: `logit(p_adj) = logit(p) + ln(pi_t/(1-pi_t)) - ln(pi_tr/(1-pi_tr))`. 4. Select simplest model within 1 SE of best mean log-loss.
- **Configuration Keys & Defaults:** `configs/models/*.yaml` & `configs/global.yaml`: `seeds=[42,101,202,303,404]`, `calibration=sigmoid`, `min_isotonic_samples=1000`.
- **Edge Cases & Failure Modes:** Small sample `n < 1000` blocks isotonic overfitting unless explicitly overridden in P6 ablation; single-class folds fail fast.
- **Leakage, Privacy & Safety Considerations:** No default SMOTE (calibration cost demonstrated in P6); deployment bundles persist SHA-256 data hashes and git provenance.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `adjust_probability_prior_shift(0.50, 0.6154, 0.10); assign_risk_band(0.62)` → Output: `{"shifted_prob": 0.0649, "band_at_0_62": ["high", "High Risk (>= 0.50)"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.models.calibration` (`src/cdss/models/calibration.py`)

- **Purpose & Why It Exists:** Out-of-fold probability calibration & Bayes prior-shift adjustment (`cdss.models.calibration`, L4, §3.2a, P5). — §6 P5 (`D-018`, `L1`, `L4`): multi-seed CV modelling, TPE Optuna `log_loss` tuning, inner-CV Platt calibration, Bayes prior-shift adjustment, 3 operating points, and reproducible versioned bundles.
- **Position in the Pipeline:** Upstream imports ← Standard library / pinned third-party packages (`pyproject.toml`) | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `class OutOfFoldCalibrator`; `class CalibratedPipelineWrapper`; `fit_oof_calibrated_pipeline(pipeline_factory: Callable[[], Any], X_train: Any, y_train: np.ndarray, inner_cv: Any, groups_train: Optional[np.ndarray]=None, method: str='sigmoid', allow_small_isotonic_ablation: bool=False) -> CalibratedPipelineWrapper`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Train `dummy`, `hf_parsimony`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`, `xgb`, `catboost`, `mlp`. 2. Tune via Optuna `TPESampler` minimizing inner-CV log-loss (`-mean(y*log(p)+(1-y)*log(1-p))`). 3. Calibrate via Platt sigmoid (`n < 1000`); Bayes prior-shift: `logit(p_adj) = logit(p) + ln(pi_t/(1-pi_t)) - ln(pi_tr/(1-pi_tr))`. 4. Select simplest model within 1 SE of best mean log-loss.
- **Configuration Keys & Defaults:** `configs/models/*.yaml` & `configs/global.yaml`: `seeds=[42,101,202,303,404]`, `calibration=sigmoid`, `min_isotonic_samples=1000`.
- **Edge Cases & Failure Modes:** Small sample `n < 1000` blocks isotonic overfitting unless explicitly overridden in P6 ablation; single-class folds fail fast.
- **Leakage, Privacy & Safety Considerations:** No default SMOTE (calibration cost demonstrated in P6); deployment bundles persist SHA-256 data hashes and git provenance.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p12_qa_and_determinism.py::test_training_determinism_identical_seed_bitwise_equal`
- **Worked Example (Executed Code Output):** Call: `adjust_probability_prior_shift(0.50, 0.6154, 0.10); assign_risk_band(0.62)` → Output: `{"shifted_prob": 0.0649, "band_at_0_62": ["high", "High Risk (>= 0.50)"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.models.p5_trainer` (`src/cdss/models/p5_trainer.py`)

- **Purpose & Why It Exists:** P5 Multi-seed CV modeling, Optuna log-loss tuning, OOF calibration & 1-SE selection (`cdss.models.p5_trainer`, §6 P5). — §6 P5 (`D-018`, `L1`, `L4`): multi-seed CV modelling, TPE Optuna `log_loss` tuning, inner-CV Platt calibration, Bayes prior-shift adjustment, 3 operating points, and reproducible versioned bundles.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.data.provenance`, `cdss.data.registry`, `cdss.data.splits`, `cdss.eval.bootstrap`, `cdss.eval.comparison` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `evaluate_single_model_multiseed(dataset_key: str, model_key: str, X_df: pd.DataFrame, y: np.ndarray, groups: Optional[np.ndarray], seeds: List[int], n_splits: int, n_trials: int, n_boot: int, metrics_dir: Path) -> Dict[str, Any]`; `apply_one_se_selection(candidates: List[Dict[str, Any]]) -> Dict[str, Any]`; `run_p5_training(datasets: Tuple[str, ...]=CANONICAL_DATASET_KEYS, n_trials_override: Optional[int]=None, seeds_override: Optional[List[int]]=None, n_boot_override: Optional[int]=None) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Train `dummy`, `hf_parsimony`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`, `xgb`, `catboost`, `mlp`. 2. Tune via Optuna `TPESampler` minimizing inner-CV log-loss (`-mean(y*log(p)+(1-y)*log(1-p))`). 3. Calibrate via Platt sigmoid (`n < 1000`); Bayes prior-shift: `logit(p_adj) = logit(p) + ln(pi_t/(1-pi_t)) - ln(pi_tr/(1-pi_tr))`. 4. Select simplest model within 1 SE of best mean log-loss.
- **Configuration Keys & Defaults:** `configs/models/*.yaml` & `configs/global.yaml`: `seeds=[42,101,202,303,404]`, `calibration=sigmoid`, `min_isotonic_samples=1000`.
- **Edge Cases & Failure Modes:** Small sample `n < 1000` blocks isotonic overfitting unless explicitly overridden in P6 ablation; single-class folds fail fast.
- **Leakage, Privacy & Safety Considerations:** No default SMOTE (calibration cost demonstrated in P6); deployment bundles persist SHA-256 data hashes and git provenance.
- **Tests Covering It:** `test_p12_qa_and_determinism.py::test_training_determinism_identical_seed_bitwise_equal`, `test_p12_qa_and_determinism.py::test_metric_functions_hand_computed_and_mutation_spot_checks`, `test_p12_qa_and_determinism.py::test_property_fhir_probability_always_bounded`, `test_p12_qa_and_determinism.py::test_property_prior_shift_identity_and_direction`, `test_p12_qa_and_determinism.py::test_p12_packaging_citation_dockerfile_and_readme`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `adjust_probability_prior_shift(0.50, 0.6154, 0.10); assign_risk_band(0.62)` → Output: `{"shifted_prob": 0.0649, "band_at_0_62": ["high", "High Risk (>= 0.50)"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.models.thresholds` (`src/cdss/models/thresholds.py`)

- **Purpose & Why It Exists:** Decision threshold selection & risk-band helpers (`cdss.models.thresholds`, L4, §4, P5). — §6 P5 (`D-018`, `L1`, `L4`): multi-seed CV modelling, TPE Optuna `log_loss` tuning, inner-CV Platt calibration, Bayes prior-shift adjustment, 3 operating points, and reproducible versioned bundles.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `select_youden_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float`; `compute_threshold_confusion_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float, beta: float=2.0) -> Dict[str, Any]`; `compute_operating_thresholds(y_true_oof: np.ndarray, y_prob_oof: np.ndarray, dca_thresholds: Optional[List[float]]=None) -> Dict[str, Any]`; `assign_risk_band(prob: float) -> Tuple[str, str]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Train `dummy`, `hf_parsimony`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`, `xgb`, `catboost`, `mlp`. 2. Tune via Optuna `TPESampler` minimizing inner-CV log-loss (`-mean(y*log(p)+(1-y)*log(1-p))`). 3. Calibrate via Platt sigmoid (`n < 1000`); Bayes prior-shift: `logit(p_adj) = logit(p) + ln(pi_t/(1-pi_t)) - ln(pi_tr/(1-pi_tr))`. 4. Select simplest model within 1 SE of best mean log-loss.
- **Configuration Keys & Defaults:** `configs/models/*.yaml` & `configs/global.yaml`: `seeds=[42,101,202,303,404]`, `calibration=sigmoid`, `min_isotonic_samples=1000`.
- **Edge Cases & Failure Modes:** Small sample `n < 1000` blocks isotonic overfitting unless explicitly overridden in P6 ablation; single-class folds fail fast.
- **Leakage, Privacy & Safety Considerations:** No default SMOTE (calibration cost demonstrated in P6); deployment bundles persist SHA-256 data hashes and git provenance.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `adjust_probability_prior_shift(0.50, 0.6154, 0.10); assign_risk_band(0.62)` → Output: `{"shifted_prob": 0.0649, "band_at_0_62": ["high", "High Risk (>= 0.50)"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.models.train` (`src/cdss/models/train.py`)

- **Purpose & Why It Exists:** Canonical training, P5 multi-seed 1-SE selection & plug-in audit orchestrator (`cdss.models.train`, §4, P5). — §6 P5 (`D-018`, `L1`, `L4`): multi-seed CV modelling, TPE Optuna `log_loss` tuning, inner-CV Platt calibration, Bayes prior-shift adjustment, 3 operating points, and reproducible versioned bundles.
- **Position in the Pipeline:** Upstream imports ← `cdss.models.p5_trainer` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** Internal helpers / re-exports (see Appendix A). Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Train `dummy`, `hf_parsimony`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`, `xgb`, `catboost`, `mlp`. 2. Tune via Optuna `TPESampler` minimizing inner-CV log-loss (`-mean(y*log(p)+(1-y)*log(1-p))`). 3. Calibrate via Platt sigmoid (`n < 1000`); Bayes prior-shift: `logit(p_adj) = logit(p) + ln(pi_t/(1-pi_t)) - ln(pi_tr/(1-pi_tr))`. 4. Select simplest model within 1 SE of best mean log-loss.
- **Configuration Keys & Defaults:** `configs/models/*.yaml` & `configs/global.yaml`: `seeds=[42,101,202,303,404]`, `calibration=sigmoid`, `min_isotonic_samples=1000`.
- **Edge Cases & Failure Modes:** Small sample `n < 1000` blocks isotonic overfitting unless explicitly overridden in P6 ablation; single-class folds fail fast.
- **Leakage, Privacy & Safety Considerations:** No default SMOTE (calibration cost demonstrated in P6); deployment bundles persist SHA-256 data hashes and git provenance.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `adjust_probability_prior_shift(0.50, 0.6154, 0.10); assign_risk_band(0.62)` → Output: `{"shifted_prob": 0.0649, "band_at_0_62": ["high", "High Risk (>= 0.50)"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.models.trees` (`src/cdss/models/trees.py`)

- **Purpose & Why It Exists:** Primary CPU gradient-boosted tree builders configured via YAML (`cdss.models.trees`, L1, §4). — §6 P5 (`D-018`, `L1`, `L4`): multi-seed CV modelling, TPE Optuna `log_loss` tuning, inner-CV Platt calibration, Bayes prior-shift adjustment, 3 operating points, and reproducible versioned bundles.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.seeds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `build_tree_estimator(model_key: str) -> Any`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Train `dummy`, `hf_parsimony`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`, `xgb`, `catboost`, `mlp`. 2. Tune via Optuna `TPESampler` minimizing inner-CV log-loss (`-mean(y*log(p)+(1-y)*log(1-p))`). 3. Calibrate via Platt sigmoid (`n < 1000`); Bayes prior-shift: `logit(p_adj) = logit(p) + ln(pi_t/(1-pi_t)) - ln(pi_tr/(1-pi_tr))`. 4. Select simplest model within 1 SE of best mean log-loss.
- **Configuration Keys & Defaults:** `configs/models/*.yaml` & `configs/global.yaml`: `seeds=[42,101,202,303,404]`, `calibration=sigmoid`, `min_isotonic_samples=1000`.
- **Edge Cases & Failure Modes:** Small sample `n < 1000` blocks isotonic overfitting unless explicitly overridden in P6 ablation; single-class folds fail fast.
- **Leakage, Privacy & Safety Considerations:** No default SMOTE (calibration cost demonstrated in P6); deployment bundles persist SHA-256 data hashes and git provenance.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `adjust_probability_prior_shift(0.50, 0.6154, 0.10); assign_risk_band(0.62)` → Output: `{"shifted_prob": 0.0649, "band_at_0_62": ["high", "High Risk (>= 0.50)"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.models.tuning` (`src/cdss/models/tuning.py`)

- **Purpose & Why It Exists:** Inner-CV bounded Optuna hyperparameter tuning optimizing log-loss (`cdss.models.tuning`, §2.3, P5). — §6 P5 (`D-018`, `L1`, `L4`): multi-seed CV modelling, TPE Optuna `log_loss` tuning, inner-CV Platt calibration, Bayes prior-shift adjustment, 3 operating points, and reproducible versioned bundles.
- **Position in the Pipeline:** Upstream imports ← `cdss.config`, `cdss.models.baselines`, `cdss.models.trees`, `cdss.seeds` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `build_estimator_with_params(model_key: str, params: Dict[str, Any], seed: int) -> Any`; `run_optuna_study(model_key: str, pipeline_factory: Callable[[Any], Any], X_train: Any, y_train: np.ndarray, groups_train: Optional[np.ndarray]=None, n_trials: Optional[int]=None, inner_splits: Optional[int]=None, seed: Optional[int]=None) -> Dict[str, Any]`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Train `dummy`, `hf_parsimony`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`, `xgb`, `catboost`, `mlp`. 2. Tune via Optuna `TPESampler` minimizing inner-CV log-loss (`-mean(y*log(p)+(1-y)*log(1-p))`). 3. Calibrate via Platt sigmoid (`n < 1000`); Bayes prior-shift: `logit(p_adj) = logit(p) + ln(pi_t/(1-pi_t)) - ln(pi_tr/(1-pi_tr))`. 4. Select simplest model within 1 SE of best mean log-loss.
- **Configuration Keys & Defaults:** `configs/models/*.yaml` & `configs/global.yaml`: `seeds=[42,101,202,303,404]`, `calibration=sigmoid`, `min_isotonic_samples=1000`.
- **Edge Cases & Failure Modes:** Small sample `n < 1000` blocks isotonic overfitting unless explicitly overridden in P6 ablation; single-class folds fail fast.
- **Leakage, Privacy & Safety Considerations:** No default SMOTE (calibration cost demonstrated in P6); deployment bundles persist SHA-256 data hashes and git provenance.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`, `test_p4_to_p6_gates.py::test_p4_clinical_derived_equations_and_guards`
- **Worked Example (Executed Code Output):** Call: `adjust_probability_prior_shift(0.50, 0.6154, 0.10); assign_risk_band(0.62)` → Output: `{"shifted_prob": 0.0649, "band_at_0_62": ["high", "High Risk (>= 0.50)"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`

### `cdss.seeds` (`src/cdss/seeds.py`)

- **Purpose & Why It Exists:** Deterministic seed utilities for CPU-only reproducibility (Operating Rule #8, §4). — §6 P0 core foundation (`D-016`): Pydantic YAML config validation, deterministic seeding, zero-PII JSON logging, and CLI dispatch.
- **Position in the Pipeline:** Upstream imports ← `cdss.config` | Downstream → consumed by higher layers / CLI / UI / tests.
- **Public API:** `get_global_seed() -> int`; `set_global_seed(seed: Optional[int]=None) -> int`. Full AST-parsed signatures & parameter types appear in Appendix A.
- **Algorithm (Step-by-Step & Formulas):** 1. Load YAML via `yaml.safe_load` and validate types/bounds with Pydantic. 2. Seed Python `random`, NumPy, and tree estimators identically (`seed=42`). 3. Strip row values before structured JSON logging.
- **Configuration Keys & Defaults:** `configs/global.yaml`: `reproducibility.seed=42`, `performance.max_inference_latency_ms_per_patient=50.0` (chosen for interactive BHU CPU laptops).
- **Edge Cases & Failure Modes:** Missing YAML raises `FileNotFoundError`; negative seed raises `ValueError`; `--dry-run` avoids heavy pipeline jobs.
- **Leakage, Privacy & Safety Considerations:** Zero row-level PHI/PII is emitted to logs; no hardcoded paths or magic numbers.
- **Tests Covering It:** `test_cdss_package.py::test_config_seeds_logging_and_cli`, `test_cdss_package.py::test_data_registry_cleaning_validation_splits_and_provenance`, `test_cdss_package.py::test_features_outliers_egfr_and_selection`, `test_cdss_package.py::test_models_explain_governance_eval_interop_and_app`, `test_cdss_package.py::test_cdss_reexport_wrappers_import_and_execute`
- **Worked Example (Executed Code Output):** Call: `load_validated_global_config().reproducibility.seed` → Output: `{"seed": 42, "latency_budget_ms": 50.0, "risk_bands_keys": ["low_max", "moderate_max", "high_max"]}`
- **Known Limitations / Future Work:** See `docs/source/08_future_work.md` and `docs/source/11_open_questions.md` (`TODO-VERIFY` items).
- **Change History:** `v1.1.0 | 2026-12-19 | Documented under §7.2 module template with executed worked examples.`
