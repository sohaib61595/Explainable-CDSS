# Runtime Execution, Changes & Failure Log (`docs/source/00_execution_and_runtime_log.md`)

This living log tracks every chronological step performed, architectural changes, runtime test/build failures, root causes, and future planned increments during development and execution.

---

## Log Entry [2026-11-15 → 2026-11-22] — Initial Prototype Baseline
- **Step:** Built Phase 1 profiling (`src/data/profiling.py`), zero-leakage RandomForest baseline pipelines, SHA-256 hash chain (`src/audit/hash_chain.py`), React SPA (`react_app/`), and initial PyInstaller desktop `.exe` wrapper (`desktop/main_desktop.py`).
- **Failures & Fixes Recorded:**
  - *Failure:* PowerShell nested-quote escaping in inline Python invocation failed parsing -> *Fix:* Routed commands via `-m` modules and script files.
  - *Failure:* `pytest` failed collection with `ModuleNotFoundError: No module named 'src'` -> *Fix:* Added `tests/conftest.py` inserting project root into `sys.path`.
  - *Failure:* `PatientDirectory.jsx` failed Vite bundle due to unexported `CloudCheck` icon & alias `exportFHIRBundle` missing -> *Fix:* Replaced icon with `Cloud` and exported `exportFHIRBundle` alias in `api.js`.

---

## Log Entry [2026-12-07 11:14–11:46] — Literature Traceability (L1–L11) Implementation
- **Step 1 (Dependencies):** Installed `lime-0.2.0.1` and `interpret-core-0.7.8` after resolving pip console progress stall using `--progress-bar off`. Verified `lightgbm`, `xgboost`, `catboost`, `shap`, `lime`, and `interpret.glassbox` imports.
- **Step 2 (L3/L4 Modules):** Added `src/data/missingness.py`, updated `src/data/preprocessing.py` with train-fold `MissingnessThresholdFilter` & `add_indicator=True`, built `src/models/calibration_and_dca.py`, `src/evidence/retriever.py`, `src/models/surrogate_rules.py`, `src/audit/privacy_aspect.py`, `src/audit/kill_switch.py`, `src/audit/stress_tests.py`, `src/audit/robustness_and_bias.py`, and `src/audit/governance_metrics.py`.
- **Failures & Fixes Recorded:**
  - *Failure (Silent Bug Found During Artifact Audit):* First CV run produced `treeshap_vs_ebm_native.mean_spearman_rank_corr: 0.0` in `explainer_crosscheck.json` because `ExplainableBoostingClassifier` was given an unlabeled NumPy array (`feature_0000` names mismatched SHAP `feature_names`).
    - *Root Cause Fix:* Wrapped train/eval matrices in `pd.DataFrame(..., columns=feature_names)` in `src/models/explain.py` and re-ran training. EBM Top-3 Jaccard overlap rose accurately (`0.1833 -> 0.7417` CKD, `0.4000 -> 0.8333` Diabetes, `0.1667 -> 0.6833` HF, `0.2583 -> 0.5917` Triage).
  - *Failure (API Test Assertion):* `tests/test_api.py::test_api_predict_and_audit` failed (`assert 0 == 1`) because `ml_pipeline/server.py` imported `cdss_engine` alongside `ml_pipeline.cdss_engine` as separate `sys.modules` entries.
    - *Root Cause Fix:* Standardized import to `import ml_pipeline.cdss_engine as cdss_engine` and read `cdss_engine.AUDIT_LOG_PATH` dynamically inside `/api/audit`. All 20 pytest cases passed cleanly (`3.38s`).
  - *Failure (PyInstaller `collect_all` Crash & Bloat):*
    1) `collect_all('xgboost')` crashed importing `xgboost.testing` -> missing `hypothesis`.
    2) Switching to `collect_data_files`/`collect_dynamic_libs` still pulled transitive `torch`/`torchvision`/`onnxruntime`/`tensorflow` CUDA DLLs via `sklearn.externals.array_api_compat`, stalling EXE compilation >800s (`task-789` cancelled cleanly).

---

## Log Entry [2026-12-07 11:58] — Scope & Architecture Upgrade (§2.1, §2.2, §2.3)
- **Step:** Received §2 Scope & Key Design Decisions:
  1. Refactor core architecture around dataset-agnostic plug-in abstractions: **`DatasetAdapter`** (`src/core/adapter.py`), **`ModelSpec`** (`src/core/model_spec.py`), **`DiseaseModule`** (`src/core/disease_module.py`), plus disease adapters & per-disease YAML configs (`configs/diseases/*.yaml`) so adding a new disease requires zero core code changes.
  2. Replace SOFA/APACHE checks with **per-disease Clinical Expectation Tables (`§6 P7.6`)** audited directly against learned SHAP directions and surrogate monotonicity.
  3. Trigger the **"Too-Good-to-Be-True" Audit (`§6 P4.5`)** automatically whenever CV AUROC $\ge 0.98$ (CKD `0.9998`, Early Diabetes `0.9925`), inspecting feature separability, duplicate leakage, and single-feature ablation drop tests rather than uncritically celebrating high AUROC.
  4. Generate **React UI intake forms dynamically from `/api/adapters` metadata** (field types, units, valid ranges, EN/Urdu labels) rather than hard-coded fields, and display explicit disjoint-cohort panel disclosures (§2.1.4).
  5. Pin full §2.3 tech stack in **`pyproject.toml`** (including `pandera`, `pydantic`, `optuna`, `plotly`, `rank_bm25`, `hypothesis`, `pytest-cov`, `ruff`, `black`, `mypy`, `pre-commit`), add `.pre-commit-config.yaml`, `tools/build_docx.py`, and keep lightweight CPU-only `Interpretable-CDSS.spec` excluding `torch`/`tensorflow`/`onnxruntime`.
  6. Maintain this runtime log continuously on every step and failure.
- **Completed Execution & Verification Outcomes [2026-12-07 12:00–12:15]:**
  - *Dependencies & Toolchain:* Installed/verified `lime==0.2.0.1`, `interpret-core==0.7.8`, `pandera==0.36.0`, `optuna==4.9.0`, `plotly==5.24.1`, `rank-bm25==0.2.2`, `hypothesis==6.170.32`, `pytest-cov==7.1.0`, `ruff==0.17.6`, `black==26.12.0`, `mypy==2.4.1`, `pre-commit==4.7.0`. Pinned full dependency stack in `pyproject.toml`, `.pre-commit-config.yaml`, and `tools/build_docx.py`.
  - *Plug-in Core & Audits (`python -m src.models.plug_in_audits`, exit 0):* Packaged `models/bundles/*_v2.5.0.joblib` (`DiseaseModule`), generated interactive offline Plotly calibration/DCA charts (`reports/figures/*_calibration_dca.html`), and executed empirical audits:
    - Clinical Expectation Audit (§6 P7.6): CKD `4/4 PASS`, HF `4/4 PASS`, Early Diabetes `2/3 PASS` (`age` Spearman `-0.5061` -> `REVIEW_NEEDED`), ED Triage `2/3 PASS` (`pain_score` Spearman `-0.8245` -> `REVIEW_NEEDED`).
    - Too-Good-to-Be-True Audit (§6 P4.5): Triggered on CKD (`0.9998`, `0` dups, `hemo` AUC `0.9688` / `pcv` AUC `0.9524`) and Early Diabetes (`0.9925`, `269` exact duplicate rows); not triggered on HF (`0.7967`) or Triage (`0.9031`).
  - *React SPA & API Integration (`cd react_app; npm run build`, exit 0 in `5.44s`):* Added `/api/adapters` + `/api/models-info` audit fields in `ml_pipeline/server.py`; refactored `PatientIntake.jsx` to render dynamically from adapter metadata; added Disjoint Cohort Disclosure, Too-Good caution badges, Clinical Expectation checks, Optuna comparisons, and Plotly links in `AllDiseasesOverview.jsx` and `AboutModel.jsx`.
  - *Failures & Fixes Recorded:*
    - *Failure (`pytest` `test_offline_evidence_retriever_hybrid_bm25_tfidf`):* Test checked `"citation_id"` while `configs/evidence_cards.json` stores `"card_id"` and `"citation_source"`. *Fix:* Updated test assertions to check `"card_id"`, `"citation_source"`, `"evidence_pointer"`, `"retrieval_engine"`.
    - *Failure (`mypy` 22 static type errors across 7 files, plus hidden `evaluate.py` cleanup):* Implicit `Optional` on `data_dir`, numpy shape reassignment on `bm25_norm` & `oof_probs`, unannotated `tasks`/`checks`/`univariate_aucs` dicts. *Fix:* Annotated types explicitly and used clean `oof_avg = oof_probs / oof_counts` across downstream bootstrap/DCA metrics in `src/models/evaluate.py`. Re-ran `mypy` -> **`Success: no issues found in 29 source files`**.
    - *Failure (`ruff check` 206 -> 78 -> 6 items):* Unsorted/unused imports, whitespace in blank lines, `E402` module imports below Frozen/Windows `sys.path.insert`, and `E701`/`E722` in legacy `ml_pipeline/preprocess.py`. *Fix:* Cleaned imports/whitespace, replaced bare `except:` and inline colons in `ml_pipeline/preprocess.py`, added `[tool.ruff.lint] select=["E","F","W"] ignore=["E501","E402"]` in `pyproject.toml`. Re-ran `ruff check` -> **`All checks passed!`**.
    - *Re-run Verification (`pytest --cov=src`, `make_pipeline.py check-only`):* **`29 passed`** in `37.87s` (0 failures, 46% total statement coverage across `src/`, 94-100% on core/adapters/audit/retriever modules); `check-only` -> `ALL CHECKS PASSED CLEANLY`.
- **Next Action:** Update `Interpretable-CDSS.spec` `excludes` to block GPU/DL bloat (`torch`, `torchvision`, `onnxruntime`, `tensorflow`, `cv2`, etc.) and build standalone `dist\Interpretable-CDSS\Interpretable-CDSS.exe`.

---

## Log Entry [2026-12-07 12:17–12:27] — §3 Datasets Provenance, Trap Audits & Calibration Upgrades
- **Step 1 (Immutable Raw Mirrors & SHA-256 Registry):** Copied unmodified source CSVs into gitignored `data/raw/{heart_failure,diabetes_early,ckd,triage_acuity}/` (preserving `datasets/*.csv` aliases) with verified bit-exact SHA-256 checksums (`heart_failure`: `335c39...`, `diabetes_early`: `cbc201...`, `ckd`: `cd558e...`, `triage_acuity`: `da358b...`). Created individual `data_cards/*.md` records and updated `docs/source/01_data_cards.md`, `02_model_card.md`, `07_decision_log.md` (`D-009`–`D-011`) with the **Geographic Provenance Caveat** (only Faisalabad HF is Pakistani; Diabetes is Bangladesh, CKD is India, Triage is MIMIC-IV USA).
- **Step 2 (§3 Trap Audits & Ablations — `python -m src.models.section3_ablations`, exit 0):**
  - *§3.1 `heart_failure`:* Deployable CatBoost (`AUC 0.7967`) vs non-deployable with-`time` leak simulation (**`AUC 0.9137`, `+0.1170` inflation**, `deployable=False`); 2-feature parsimony `serum_creatinine` + `ejection_fraction` (**`AUC 0.7809`**); `log1p(CPK)` ablation (`0.7967` vs `0.7967` on CatBoost, `0.7132` vs `0.7159` on MLP).
  - *§3.2 `diabetes_early`:* Ungrouped 5×3 CV (**`AUC 0.9925`**) vs **`GroupKFold` on duplicate hashes (`AUC 0.9528`)** vs deduplicated 251-row CV (**`AUC 0.9568`**); flagged `gender` SHAP share (`11.73%`, Female positivity `90.10%` vs Male `44.82%`).
  - *§3.3 `ckd`:* Logged exact substitutions (`ckd_cleaning_log.json`: `3` tab/whitespace trims `row 188 dm='\tno'`, `rows 37 & 230 target='ckd\t'`; `1,012` empty->`NaN`; **`sex_column_present=False`, `ckd_epi_egfr_computable_on_csv=False`**). Non-circularity ablation: full 24 feat (`AUC 0.9997`) -> no direct renal markers (`AUC 0.9987`) -> soft signals only (`AUC 0.9980`).
- **Step 3 (Bayes Prior-Shift Recalibration & UI Integration):** Added `adjust_probability_prior_shift` (`cdss_engine.py`), `expectedDiabetesPrevalence` (`server.py`), Community Prevalence slider + Provenance banners across `PatientIntake.jsx`, `PrimaryRiskSummary.jsx`, `AllDiseasesOverview.jsx`, and `AboutModel.jsx`. Rebuilt React SPA (`npm run build`, exit `0` in `6.11s`).
- **Failures & Fixes Recorded:**
  - *Failure (`ruff` 3 unused imports):* Flagged `json`/`Optional` in `src/core/disease_module.py` and `np` in `src/models/plug_in_audits.py`. *Fix:* Removed unused imports via `ruff check --fix` -> `All checks passed!`.
  - *Verification Runs:* `mypy src --ignore-missing-imports` -> **`Success: no issues found in 30 source files`**; `make_pipeline.py check-only` -> **`ALL CHECKS PASSED CLEANLY`**; `pytest tests/ --cov=src --cov-report=term-missing` -> **`32 passed`** in `117.38s` (`0` failures, `43%` total coverage across `src/` including new CLI ablation script).
- **Previous EXE Build Cancelled:** Stopped `task-1180` prior to completion in order to incorporate §3.4–§3.6 upgrades first.

---

## Log Entry [2026-12-07 12:30–12:44] — §3.4 Synthetic ED Triage, §3.5 MIMIC-IV Adapter & §3.6 Canonical Schema
- **Step 1 (§3.4 Forensic Provenance & Lineage Audit — `python -m src.models.ed_triage_audit`):**
  - Audited `datasets/triage.csv` (`4,000 × 11`): isolated exact transition at row `222` (`0..221` original MIMIC-IV-ED demo rows, `subject_id <= 10040025`, `n=207` non-null acuity, odd respiratory rate `7.54%` vs `3,778` augmented rows `222..3999` with `3,682` synthetic `subject_id > 10040025`, `0` unseen chief complaints, odd respiratory rate rising to `47.73%`). Recorded in `data_cards/ed_triage.md` under *Synthetic provenance*.
  - Implemented `VitalPlausibilityTransformer` (°C->°F detection, clipping bounds) + train-fold `ChiefComplaintTextExtractor` + `CountVectorizer`, and evaluated ED-B (`ESI <= 2` without `acuity`): Naive ungrouped 5×3 CV `[SYNTHETIC]` (`AUC 0.9254`, `Brier 0.1232`) vs **`StratifiedGroupKFold` on reconstructed `source_row_id` (`219` parent stays) `[SYNTHETIC]` (`AUC 0.7607`, `-0.1647` clone leak removed)** vs **`real-data sanity check (n=207, AUC 0.6621)`**. Marked **ED-A** (`disposition == ADMITTED`) as `BLOCKED_MISSING_EDSTAYS_CSV`.
- **Step 2 (§3.5 MIMIC-IV Demo Relational Adapter & §3.6 Canonical Schema):**
  - Created `src/adapters/mimic_demo_adapter.py` (`MimicDemoRelationalAdapter`, ODbL 1.0 non-redistribution guard, `d_labitems` dict, ICD-10 trajectory, ED linkage, FHIR R4 `Bundle`) and `data_cards/mimic_demo.md`.
  - Created `configs/canonical_schema.yaml` (`loinc: null`, `snomed_ct: null` — zero guessed codes) + `/api/canonical-schema` endpoint in `ml_pipeline/server.py`, plus prominent `[SYNTHETIC]` tags across `cdss_engine.py`, `PrimaryRiskSummary.jsx`, `AllDiseasesOverview.jsx`, `AboutModel.jsx`, `README.md`, `02_model_card.md`, `07_decision_log.md` (`D-012`–`D-015`), and `10_open_questions.md`. Rebuilt React production bundle (`cd react_app; npm run build`, `exit 0` in `6.80s`).
- **Failures & Fixes Recorded:**
  - *Failure (`mypy` `ed_triage_audit.py:258`):* `lgb_kwargs` inferred as `dict[str, float]` -> failed unpacking into `LGBMClassifier`. *Fix:* Explicit `lgb_kwargs: Dict[str, Any]` annotation.
  - *Failure (`pytest` `test_section34_ed_triage_plausibility_cc_norm_and_group_audit`):* `normalize_chief_complaint("  SOB, CP, N/V/D  ")` replaced `/` before matching `"n/v/d"`. *Fix:* Applied `CC_SYNONYM_MAP` longest-first with lookaround word boundaries *before* punctuation stripping, and re-ran `python -m src.models.ed_triage_audit` cleanly.
  - *Re-run Verification:* `ruff check` -> `All checks passed!`; `mypy src --ignore-missing-imports` -> `Success: no issues found in 32 source files`; `scripts/make_pipeline.py check-only` -> `ALL CHECKS PASSED CLEANLY`; `pytest tests/ --cov=src --cov-report=term-missing` -> **`35 passed` in `92.54s`** (`0` failures, `46%` total statement coverage).
- **Completed EXE Build [2026-12-07 12:54]:**
  - `PyInstaller --clean --noconfirm Interpretable-CDSS.spec` (`task-1296`) exited `0` (`650.88s`), producing `dist\Interpretable-CDSS\Interpretable-CDSS.exe` (`78,401,118 bytes`, `_internal` `903.3 MB`).
  - Verified **`0` PyTorch/CUDA/ONNX/TensorFlow binaries**, **`0` clinical raw CSV datasets bundled**, `configs/canonical_schema.yaml` + `react_app/dist/index.html` bundled cleanly inside `dist\Interpretable-CDSS\_internal\`.


---

## Log Entry [2026-12-07 12:56–13:14] — §4 Canonical Package Layout (`src/cdss/`) & §5 Definition of Done
- **Step 1 (§4 Hierarchy & Config Externalization):**
  - Populated `configs/datasets/{heart_failure,diabetes_early,ckd,ed_triage}.yaml` and `configs/models/{lr_l1,cart,ebm,rf,xgb,lgbm,catboost,mlp}.yaml`; added `performance` & `risk_bands` sections to `configs/global.yaml`.
  - Created versioned directories `models/{heart_failure,diabetes_early,ckd,ed_triage}/v2.5.0/{model.joblib,card.json,metrics.json,data_hash.txt}`, `Dockerfile`, `CHANGELOG.md`, `docs/VERSION` (`2.5.1`), `docs/templates/data_card_template.md`, `notebooks/README.md`, `reports/tables/model_summary.csv`, and expanded `Makefile` / `.pre-commit-config.yaml` / `pyproject.toml`.
- **Step 2 (`src/cdss/` Package & Google Docstrings §5):**
  - Implemented clean §4 package structure across `cdss` (`config.py`, `seeds.py`, `logging_utils.py`, `cli.py`, `data/`, `features/`, `models/`, `explain/`, `evidence/`, `governance/`, `eval/`, `interop/`, `app/` i18n EN/UR), enforcing explicit type hints and Google-style docstrings (`Purpose`, `Why`, `Args`, `Returns`, `Raises`, `Example`) and recording `D-016` in `docs/source/07_decision_log.md`.
- **Failures & Fixes Recorded:**
  - *Failure (`ruff` unused imports):* Flagged `np` in `src/cdss/eval/latency.py` and `Any` in `src/cdss/explain/faithfulness.py`. *Fix:* Cleaned via `ruff check --fix`.
  - *Failure (`mypy` 6 type errors across `ml_pipeline/cdss_engine.py` & `src/cdss/models/train.py`):* Unannotated module-level caches (`PIPELINES`, `SURROGATES`, `METADATA`, `EVAL_METRICS`), `parsed_target_prev` None-multiplication check, and `train.py` importing non-existent `main` instead of `train_all_models`. *Fix:* Added explicit `Dict[str, Any]` / None guard annotations and imported `train_all_models`.
  - *Failure (`pytest` `KeyError: 'project'`):* `src/cdss/seeds.py` & `cli.py` initially referenced `cfg["project"]["global_seed"]`, whereas `configs/global.yaml` uses `cfg["reproducibility"]["seed"]`. *Fix:* Updated `seeds.py`, `cli.py`, and `test_cdss_package.py`.
  - *Failure (`pytest` `FileNotFoundError` vs `ValueError`):* `build_baseline_estimator("unknown_model")` raised `FileNotFoundError` looking up missing YAML; corrected test to expect `FileNotFoundError` for missing YAML and `ValueError` for unsupported baseline key (`"lgbm"`).
  - *Failure (`yaml.parser.ParserError` on `i18n/en.yaml`, `i18n/ur.yaml`, `evidence/kb/guidelines.yaml`):* Top header comments used Python `"""..."""` instead of YAML `#`. *Fix:* Converted comments to `#`, fixing YAML loading (`test_cdss_package.py`) and supplying full baseline vitals so intake compliance check passed cleanly.
- **Final Verification (`python scripts/make_pipeline.py check`, exit `0`):**
  - `ruff check src tests ml_pipeline scripts tools` -> **`All checks passed!`**
  - `black --check src/cdss tests/test_cdss_package.py` -> **`73 files would be left unchanged.`**
  - `mypy src --ignore-missing-imports` -> **`Success: no issues found in 104 source files`**
  - `pytest tests/ --cov=src/cdss --cov-fail-under=85` -> **`40 passed` in `115.10s` (`0` failed, `0` skipped), `99.04%` coverage (`518/523` statements)**
  - `verify_artifacts()` & `docs-check` -> **`ALL CHECKS PASSED CLEANLY`** (`ER=0.9659`, `SR=1.0`).


---

## Log Entry [2026-12-07 13:15–13:22] — §6 P0–P3 Gates, DOCX Build & GitHub Remote Prep
- **Step 1 (P0–P3 Completion & Gates `G0`–`G2`):**
  - Created [`docs/source/05_module_reference.md`](05_module_reference.md) phase status table (`P0`–`P3` marked **Done**) and [`docs/source/03_datasets.md`](03_datasets.md) dataset summary.
  - Upgraded `src/cdss/config.py` with Pydantic validation models (`GlobalConfigModel`, `DatasetConfigModel`), `src/cdss/cli.py` (`data|train|explain|evaluate|report|app|version|datasets|check-config`), `src/cdss/data/schema.py` (`FeatureSpec`), `src/cdss/data/registry.py` (`load(key)`), `src/cdss/data/cleaning.py` (`clean_dataframe_with_audit` writing `reports/tables/cleaning_<key>.json`), and `src/cdss/data/splits.py` (`make_cv`, `export_split_diagnostics` writing `reports/tables/splits_<key>.csv` with `index_overlap=0`, `group_overlap=0`).
  - Upgraded `tools/build_docx.py` with `python-docx` fallback (since `pandoc` CLI is absent on PATH) producing unified [`docs/CDSS_Project_Documentation.docx`](../CDSS_Project_Documentation.docx).
  - Generated real P1–P3 tabular artifacts: `reports/tables/profile_{heart_failure,diabetes_early,ckd,ed_triage}.csv`, `cleaning_*.json`, `splits_*.csv`, and `reports/figures/data_missingness_overview.png`.
- **Failures & Fixes Recorded:**
  - *Failure (`NameError: name 'Optional_Path' is not defined` in `src/cdss/data/cleaning.py`):* Annotation helper placed at EOF below signature. *Fix:* Used `Optional[Path] = None`.
  - *Failure (`mypy` `src.data.profiling has no attribute main` in `src/cdss/cli.py:77`):* Module exposes `run_profiling`. *Fix:* Imported `run_profiling` directly.
- **Final Verified Run (`python scripts/make_pipeline.py check`, `exit 0`):**
  - `ruff check src tests ml_pipeline scripts tools` -> **`All checks passed!`**
  - `black --check src/cdss tests/test_cdss_package.py tests/test_p0_p3_gates.py` -> **`74 files would be left unchanged.`**
  - `mypy src --ignore-missing-imports` -> **`Success: no issues found in 104 source files`**
  - `pytest tests/ --cov=src/cdss --cov-fail-under=85` -> **`44 passed` in `128.06s` (`0` failed, `0` skipped) — `src/cdss` coverage `94.95%` (`658/693` statements)**
  - `docs-check` & `check-only` -> **`DOCS CHECK PASSED CLEANLY`** (`Governance ER Proxy: 0.9659 | SR Proxy: 1.0`).


---

## Log Entry [2026-12-08 11:27–12:15] — Repo Cleanup, Uniform React UI Polish & §6 P4–P6 Execution (`GATE G3` & `GATE G4`)
- **Step 1 (Repository Cleanup & React UI Spacing Uniformity Without Layout Change):**
  - Removed unreferenced legacy artifacts (`ui/`, `stitch_interpretable_cdss_ui_design/`, root `index.html`, root dummy `package.json`, `inspect_datasets.py`, superseded `ml_pipeline/preprocess.py` & `ml_pipeline/train_models.py`, legacy `models/*_model.joblib`, `models/evaluation_report.json`, and transient caches `catboost_info/`, `cachedir/`, `build/`).
  - Normalized `react_app/src/` shell (`App.jsx`, `Header.jsx`, `Sidebar.jsx`, `index.css`) and all 8 views (`PatientDirectory`, `PatientIntake`, `PrimaryRiskSummary`, `AllDiseasesOverview`, `AboutModel`, `ClinicalGuidelines`, `PatientCounselling`, `AuditHistory`) onto unified tokens (`.cdss-card`, `.cdss-page-header`, `.cdss-section-header`, `.cdss-tile`, `.cdss-input`, `.cdss-btn-primary`, `.cdss-btn-secondary`), deterministic 96px (`top-24` / `pt-24`) header clearance, `border-l-4 border-transparent` inactive nav alignment, print gutter reset, and `desktop/main_desktop.py` title `Interpretable-CDSS v2.5-RESEARCH`.
  - Built updated React SPA cleanly via `cd react_app; npm run build` (`vite build` succeeded in `5.30s`).
- **Step 2 (P4 Feature Pipeline & P4.5 `GATE G3` Leakage Audits):**
  - Implemented `FoldMissingnessIndicator`, `LiLowMissingnessFilter`, per-column `IQRWinsorizer` (excluding `creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`, `pain_score`), guarded `ClinicalDerivedTransformer` (HF adds `egfr_ckd_epi_2021`, ED adds `shock_index`, `pulse_pressure`, `mean_arterial_pressure`, CKD adds `[]` without fabricating sex or inferring `bu` as BUN), `FilterFeatureSelector`, and `build_feature_pipeline`.
  - Executed `cdss.data.leakage_audit.run_all_leakage_audits()` -> `reports/audit/leakage_{heart_failure,diabetes_early,ckd,ed_triage}.json` all `PASS` (`mean_permuted_auc`: `0.4923`, `0.4964`, `0.4903`, `0.5018`; zero group straddling; isolated transformer state).
- **Step 3 (P5 Multi-Seed Modelling, 1-SE Selection & P6 Evaluation `GATE G4`):**
  - Ran `run_p5_training()` (`37` `<dataset>_<model>_run.json` reports, 5 seeds `[42, 101, 202, 303, 404]`, TPE Optuna log-loss tuning, OOF Platt calibration, 2,000-bootstrap CIs, 3 operating thresholds, `models/<key>/v2.5.1/` bundles). Pre-registered 1-SE winners: HF=`rf` (`loss=0.5043, AUC=0.7973`), Diabetes=`catboost` (`0.2214, 0.9708`), CKD=`lr_l1` (`0.0058, 1.0000`), ED `[SYNTHETIC]`=`xgb` (`0.4233, 0.8913`).
  - Ran `run_all_p6_ablations()` + `export_all_p5_p6_tables_and_figures()`: confirmed SMOTE calibration degradation (`HF lr_l1` ECE `0.0584 -> 0.1240`, `log_loss 0.5363 -> 0.5932`), small-n isotonic overfitting (`CKD` `0.0838` vs `sigmoid` `0.0452`), native-NaN tree advantage (`ed_triage` LGBM AUC `0.8384` vs `0.8202`), Nadeau–Bengio tree superiority over MLP (`HF p=0.000666`, `ED p=0.021956`), learning curves, and honest `INSUFFICIENT_EVIDENCE` subgroup power guards.
- **Failures & Fixes Recorded:**
  - *Failure (`run_fit_contamination_probe` on `ckd`):* `ValueError: operands could not be broadcast together with shapes (31,) (30,)` when training subset size changed indicator column selection. *Fix:* Compare `means_a.shape != means_b.shape` before `np.allclose` in `leakage_audit.py`.
  - *Failure (`TypeError: got multiple values for keyword argument 'random_state'` in `baselines.py`):* Python ternary skipped `cfg.pop('random_state')` when `seed_override` was supplied. *Fix:* Always pop `random_state` first.
  - *Failure (`sklearn 1.8 UserWarning` on `lr_l1`):* `penalty='l1'` defaulted to `l1_ratio=0.0`. *Fix:* Updated `configs/models/lr_l1.yaml` to `l1_ratio: 1.0`.
  - *Failure (`EBM` slow runtime `>7m` on `p5_trainer.py` & `ed_triage` missing SHA-256 hash path):* Adjusted `ebm.yaml` (`outer_bags=3, max_rounds=1200`), set `interactions=0` on `n>1000`, added Optuna per-study timeouts, and fixed `raw_map['ed_triage']` to `data/raw/triage_acuity/triage.csv` (`sha256=da358b6e12d0...`).
  - *Failure (`mypy` 18 errors in `ablations.py` & `outliers.py`):* Typed `loaded` explicitly as `Dict[str, Tuple[pd.DataFrame, np.ndarray, Optional[np.ndarray]]]` and narrowed `isinstance(X, pd.DataFrame)` -> `0` mypy errors across `108` files.
- **Final Verified Run (`python tools/build_docx.py` & `python scripts/make_pipeline.py check`, `exit 0`):**
  - `ruff check src tests ml_pipeline scripts tools` -> **`All checks passed!`**
  - `black --check src/cdss tests/test_cdss_package.py tests/test_p0_p3_gates.py tests/test_p4_to_p6_gates.py` -> **`79 files would be left unchanged.`**
  - `mypy src --ignore-missing-imports` -> **`Success: no issues found in 108 source files`**
  - `pytest tests/ --cov=src/cdss --cov-fail-under=85` -> **`50 passed` in `169.14s` (`0` failed, `0` skipped) — `src/cdss` coverage `93.31%` (`1,896 / 2,032` statements)**
  - `verify_artifacts()` & `docs-check` -> **`ALL CHECKS PASSED CLEANLY`** (`Governance ER Proxy: 0.9659 | SR Proxy: 1.0`; `docs/CDSS_Project_Documentation.docx` built cleanly at `79,573`+ bytes).

---

## Log Entry [2026-12-08 12:34–12:55] — §6 P7 Complete Explainability Engine & `GATE G5` Verification
- **Step 1 (`src/cdss/explain/` Modules, Deterministic Localization & Latency Optimization):**
  - Implemented and verified `shap_engine.py` (dual `tree_path_dependent` log-odds/probability + `interventional` comparison, Spearman `|rho| > 0.80` clustering & Ortigossa 2024 cautions, Bar/Beeswarm/Dependence PNG generation in clinical units), `lime_engine.py` (20-repeat seeded stability), `ebm_native.py` (`ExplainableBoostingClassifier` global + local importances), `agreement.py` (tri-explainer Spearman/Kendall/Top-3 Jaccard), `sanity.py` (preserving flagged `REVIEW_NEEDED` clinical mismatches without censoring), `surrogate_rules.py` (scoped `depth <= 4` CART accuracy + AUROC fidelity, completeness/consistency checks, per-leaf coverage, non-CP-Net disclaimer), `faithfulness.py` (deletion vs random deletion AUCs, insertion AUC, top-3 risk erasure drop), `stability.py` (bounded SD-scaled physiologic perturbation & binary flip stability), `sparsity.py` (80%-mass Sparsity Index vs `3–5` target), `narrative.py` (deterministic YAML template narratives from `i18n/{en,ur}.yaml` with `@lru_cache` + 3 role views `clinician`/`patient`/`developer_auditor`), `latency.py` (1,000-patient single-instance Prediction + TreeSHAP `check_additivity=False` hot path + Narrative timing), and `p7_runner.py` (also wired into `cdss.cli` `explain`, `Makefile`, and `scripts/make_pipeline.py`).
- **Step 2 (Full 4-Cohort Execution & `GATE G5` Worked Examples):**
  - Generated [`reports/metrics/p7_explainability_summary.json`](../../reports/metrics/p7_explainability_summary.json), [`reports/metrics/p7_worked_examples.json`](../../reports/metrics/p7_worked_examples.json) (`12` worked cases across Low/Borderline/High strata × `4` cohorts × `3` role views), and `12` PNG figures (`reports/figures/<key>_shap_{bar,beeswarm_p7,dependence}.png`).
  - Verified CPU `p95` end-to-end latencies below the `50.0 ms` budget across all cohorts: `heart_failure = 5.77 ms`, `diabetes_early = 12.12 ms`, `ckd = 19.82 ms`, `ed_triage [SYNTHETIC] = 11.96 ms`.
- **Failures & Fixes Recorded:**
  - *Failure (CKD raw vs encoded loader & Z-scored surrogate/perturbation space):* Early `p7_runner.py` fed already-encoded features into `.joblib` pipelines and explained post-`StandardScaler` arrays, turning CART thresholds and bounded perturbations into z-scores, while unshuffled `ckd[:120]` contained only CKD positives (`teacher_fidelity_auroc = null`). *Fix:* Loaded raw inputs compatible with fitted `.joblib` pipelines via `get_*_data_and_pipeline`, projected clinical evaluations onto pre-scaler `X_clean` wrapping `scaler.transform`, switched to deterministic stratified `80/20` splits and `120`-row cohort subsets, and documented `D-020`.
  - *Failure (Hot-path additivity call & disk YAML parsing overhead):* `latency.py` initially invoked `_extract_positive_shap_matrix` (default `check_additivity=True`) and `_load_locale` re-read YAML files per patient (`4.18 ms/patient`). *Fix:* Passed `check_additivity=False` directly inside the timed loop and cached YAML templates (`@lru_cache`, cutting narrative generation to `0.12–0.35 ms/patient`).
  - *Observation (`ed_triage [SYNTHETIC]` Interventional SHAP tie):* Production `tree_path_dependent` achieved `5.55e-16` max error across all 120 stratified ED rows (`<= 1.52e-07` across all 4 cohorts), while 1/120 rows under background-marginalized `interventional` (`data=50`) hit a LightGBM float threshold tie (`0.0096 < 0.01` internal SHAP bound); preserved and documented transparently in `02_model_card.md` §8 and `07_decision_log.md` (`D-020`).
  - *Test fixes in [`tests/test_p7_explainability.py`](../../tests/test_p7_explainability.py):* Aligned `FeatureSpec`/`ClinicalExpectation` Pydantic keyword constructors, alphabetical cluster sorting (`['map', 'sbp']`), return keys (`cluster_signed_shap`, `shap_additivity_max_abs_err`, `pii_free`), config key lookup, and added `test_p7_runner_smoke_heart_failure_to_tmp`.
- **Final Verification (`python scripts/make_pipeline.py check`, `exit 0`):**
  - `ruff check src tests ml_pipeline scripts tools` -> **`All checks passed!`**
  - `black --check src/cdss tests/test_cdss_package.py tests/test_p0_p3_gates.py tests/test_p4_to_p6_gates.py tests/test_p7_explainability.py` -> **`81 files would be left unchanged.`**
  - `mypy src --ignore-missing-imports` -> **`Success: no issues found in 109 source files`**
  - `pytest tests/ --cov=src/cdss --cov-fail-under=85` -> **`58 passed, 20 warnings` in `217.35s (0:03:37)` — `src/cdss` coverage `94.13%` (`2,438 / 2,590` statements; `src/cdss/explain` `97%`)**
  - `verify_artifacts()` & `docs-check` -> **`ALL CHECKS PASSED CLEANLY`** (`Governance ER Proxy: 0.9659 | SR Proxy: 1.0`).

---

## Log Entry [2026-12-08 13:22–20:22] — §6 P8 Evidence Grounding, P9 Governance/Security (`GATE G6`) & Desktop Backend Fix
- **Step 1 (Phase P8 Offline Guideline KB & Deterministic Retrieval — `src/cdss/evidence/`):**
  - Authored curated YAML evidence cards under `src/cdss/evidence/kb/{ckd_kdigo,diabetes_ada_who,heart_failure_esc,ed_triage_esi,pakistan_moh_stubs}.yaml` (`9` paraphrased `<=40`-word cards from opened KDIGO 2024, ADA 2024, ESC 2021, WHO PEN 2020, and AHRQ ESI sources + `3` unopened Pakistan PCS/PES/MoNHSR&C `TODO-VERIFY` stubs), validated by Pydantic `EvidenceCardSpec` in `cards.py`.
  - Implemented `KBEvidenceRetriever` (`BM25Okapi` + `TfidfVectorizer` + clinical synonym expansion over top-8 SHAP drivers + `linked_features` exact fallback + mandatory `"pending clinician review"` status) and `evaluate_p8_evidence_retrieval()` -> `reports/metrics/p8_evidence_eval.json` (`91.67%` driver keyword concordance, 100% deterministic & cited) + `reports/tables/p8_spot_check_table.csv` (blank `clinician_review_supervisor` column).
- **Step 2 (Phase P9 Governance, Security, Auditability & `GATE G6` — `src/cdss/governance/`):**
  - Implemented GORE goal hierarchy + `R-001..R-016` traceability matrix + 4 cross-cutting aspect decorators (`@enforce_input_validation_gate`, `@enforce_pii_redaction`, `@enforce_role_explanation_filter`, `@enforce_audit_logging`) in `requirements.py` & `roles.py`, alongside live project-defined ER (`1.0000`) & SR (`1.0000`) proxy checks.
  - Implemented `CanonicalAuditLedger` (`SHA256(prev_hash || canonical_json(record))` + `verify_chain()` + clinician override feedback) in `audit_log.py`, `GovernanceKillSwitch` + `TrainingDistributionGuard` (feature range + regularized Mahalanobis + `IsolationForest` OOD + SHA-256 model integrity + module flags returning `"model unavailable/insufficient data — use clinical judgement"`) in `killswitch.py`, data-driven Model Cards & 1-page AI Care Labels in `model_card.py` / `care_label.py` -> `reports/governance/*.{json,md}`, adapted Schwarz (2025) 3-family checklist (`9 Addressed / 1 Partial / 1 Not addressed`) + FIXAIH checklist in `audit_checklist.py`, and FTA diagram `reports/figures/p9_fault_tree.png` in `fault_tree.py`.
  - Expanded [`04_requirements_and_governance.md`](04_requirements_and_governance.md), [`09_regulatory_disclaimer.md`](09_regulatory_disclaimer.md) (EU AI Act `2024/1689`, US FDA CDS `§520(o)(1)(E)`, Pakistan DRAP `Medical Devices Rules 2017`), [`10_open_questions.md`](10_open_questions.md), and [`05_module_reference.md`](05_module_reference.md).
- **Step 3 (Desktop `127.0.0.1:8000` Unreachable / `console=False` Uvicorn Crash Fix & Rebuilt `.exe`):**
  - Diagnosed silent Windows `.exe` backend startup crash: `Interpretable-CDSS.spec` (`console=False`) leaves `sys.stdout`/`sys.stderr` as `None`, causing Uvicorn's default `LOGGING_CONFIG` formatter to raise `ValueError: Unable to configure formatter 'default'`; additionally, React `api.js` masked non-200 HTTP errors under the offline message.
  - Fixed `desktop/main_desktop.py` (`os.devnull` stream guards, `log_config=None`, 30s bind timeout, startup error logging) and `react_app/src/services/api.js`; rebuilt `react_app/dist/` (`vite build` in `7.53s`) and `dist/Interpretable-CDSS/Interpretable-CDSS.exe` (`78,401,877` bytes via `PyInstaller`).
- **Failures & Fixes Recorded:**
  - *Failure (`mypy` Python 3.10 backslash syntax inside f-string in `model_card.py:161` & unannotated `covered_tokens` in `evaluator.py:84`):* Moved dict summary outside f-string and added explicit `Set[str]` annotation.
  - *Failure (`test_p8_evaluator_writes_clean_summary_to_tmp`):* `csv_out.relative_to(PROJECT_ROOT)` raised `ValueError` on `tmp_path` outside workspace; guarded with `csv_out.is_relative_to(PROJECT_ROOT)`.
- **Final Verified Run (`python scripts/make_pipeline.py check`, `exit 0`):**
  - `ruff check src tests ml_pipeline scripts tools desktop` -> **`All checks passed!`**
  - `black --check` -> **`86 files would be left unchanged.`**
  - `mypy src desktop --ignore-missing-imports` -> **`Success: no issues found in 113 source files`**
  - `pytest tests/ --cov=src/cdss --cov-fail-under=85` -> **`66 passed, 22 warnings` in `326.72s (0:05:26)` — `src/cdss` coverage `91.68%` (`2,966 / 3,235` statements)**
  - `verify_artifacts()` & `docs-check` -> **`ALL CHECKS PASSED CLEANLY.`**

## Log Entry [2026-12-19] — §6 P10 Robustness, P11 9-Page Streamlit + FHIR R4 (`GATE G7`), P12 QA/Packaging (`GATE G8`) & P13 Handover (`GATE G9`, `v1.0.0`)
- **Phase P10 (Robustness & Stress Testing):**
  - Added `detect_unit_suspicion()` (`src/cdss/data/schema.py`) and `src/cdss/eval/robustness.py` (`0–50%` MCAR & `Labs Missing / Vitals Present`, `6/6` injected `mg/dL <-> umol/L` and `°C <-> °F` unit errors caught, Diabetes prior-shift adjustment cutting `5%` calibration-in-the-large error `0.1887 -> 0.0100` / `Brier 0.1013 -> 0.0276`, noise summary, 37-row cross-model/seed spread, and 7-item limitations table). Outputs: `reports/metrics/p10_robustness_summary.json`, `reports/tables/robustness_*.csv`, `reports/figures/p10_*.png`.
- **Phase P11 (Offline 9-Page Streamlit App & HL7 FHIR R4, `GATE G7`):**
  - Upgraded `src/cdss/interop/fhir.py` (`RiskAssessment`, contained `Observation`s, `basis` `#obs-*`, `probabilityDecimal`, `qualitativeRisk`, SHAP/version/disclaimer extensions, structural validator marking official HL7 JSON schema `TODO-VERIFY`).
  - Shipped `src/cdss/app/{components,pages,streamlit_app}.py` + `i18n/{en,ur}.yaml` (pages `(a)`–`(i)`, Okabe-Ito symbols, `@st.cache_resource` `<1s` warm CPU UX, Kill-Switch suppression, Patient-role redaction, EN/UR RTL with `pending native-speaker clinician review`).
  - **Runtime bugs caught & fixed during live verification:** (1) `KeyError: 'raw_value'` in `_render_page_explanation` (fixed to `s.get("value", s.get("raw_value", "N/A"))`); (2) cold-checkout `ModuleNotFoundError: No module named 'cdss'` under `streamlit run` (added `sys.path` bootstrap in `streamlit_app.py`); (3) Streamlit 1.58 `use_container_width` deprecation (switched to `width="stretch"`); (4) `subprocess.PIPE` buffer deadlock in `tools/capture_p11_screenshots.py` after sklearn/SHAP warnings on pages `(b)`–`(e)` (switched to `subprocess.DEVNULL` + `OMP_NUM_THREADS=1` + `@st.cache_data` on ED queue + `plt.close()`). Captured all 9 verified PNG screenshots (`reports/figures/app_*.png`).
- **Phase P12 (QA Pyramid & Packaging, `GATE G8`):**
  - Added `tests/test_p12_qa_and_determinism.py` (bitwise identical predictions for seed `42` on `heart_failure` `lr_l1` & `lgbm`, hand-computed metric + mutation spot checks, Hypothesis property tests for FHIR bounds & Bayes prior-shift monotonicity, `CITATION.cff`/`Dockerfile`/`README.md` checks).
  - Created `CITATION.cff` (`CC-BY-4.0`, `ODbL-1.0`), updated CPU-only `Dockerfile` (`python:3.11-slim`, ports `8501`/`8000`), `Makefile` (`streamlit-app`, `test-int`, `docker-build`, `docker-run`), and `<=10`-command `README.md` quickstart with honest build-host profile (`Windows-11-10.0.26300-SP0`, 12 logical CPUs, `7.41 GB` RAM, Python `3.13.14`, RSS `173.64 MB`, `gpu_required: false`; `docker`, `libreoffice`, `pandoc` absent on host -> recorded honestly).
- **Phase P13 (Handover Appendices, Traceability, Future Work & `v1.0.0` PDF, `GATE G9`):**
  - Created `src/cdss/eval/handover.py` exporting `21` CSV tables + `35` PNG figures into `reports/appendix/` with `APPENDIX_INDEX.md` and `reports/metrics/p12_hardware_profile.json` (P7 1,000-patient `p95` CPU latencies: HF `5.77 ms`, Diabetes `12.12 ms`, CKD `19.82 ms`, ED `[SYNTHETIC]` `11.96 ms`).
  - Added `docs/source/08_future_work.md` (full `L1–L11 -> D-001–D-022` traceability matrix + Qazi 2026 FL/DP, Khan 2024 CP-Net, prospective clinician usability, HAAZIQ/local BHU data, HF survival analysis, formal bias audits, native Urdu UX), bumped `docs/VERSION` (`1.0.0`, while keeping pre-trained model bundle directories `v2.5.1`), updated `CHANGELOG.md`, `05_module_reference.md`, `07_decision_log.md` (`D-021`, `D-022`), `10_open_questions.md`, and extended `tools/build_docx.py` with PDF export (`soffice` -> Windows **MS Word COM** fallback).
  - *Failure caught during full CI check:* `test_cdss_package.py::test_config_seeds_logging_and_cli` asserted `__version__ == "2.5.1"` because `cdss.__init__` dynamically reads `docs/VERSION` (`1.0.0`); updated test assertion to `"1.0.0"`.
  - **Pre-final full CI run (`task-2756`):** `ruff` passed, `black --check` (`92 files`), `mypy` (`114 source files`, 0 issues), `pytest` `82 passed, 1 failed` (the version assertion above), coverage **`86.26%` (`>= 85%`)**. Final re-verification + DOCX/PDF rebuild + git tag `v1.0.0` + push recorded below in commit message / response.
