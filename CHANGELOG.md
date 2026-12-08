# Changelog

## [2.5.2] - 2026-12-08
- Completed repository cleanup removing legacy static prototypes (`ui/`, `stitch_interpretable_cdss_ui_design/`, root `index.html`, `package.json`, `inspect_datasets.py`), superseded `ml_pipeline/{preprocess,train_models}.py`, unused v1 `models/*_model.joblib`, `evaluation_report.json`, and scratch caches while preserving the React + PyInstaller desktop layout cleanly with normalized spacing (`h-8` controls, `top-24` sidebar/main offset, uniform `.cdss-*` cards/inputs/buttons).
- Implemented full §6 Phases `P4`–`P6` (`GATE G3` & `GATE G4`): fold-fitted `FoldMissingnessIndicator` / `IQRWinsorizer` (excluding clinically extreme markers), guarded `ClinicalDerivedTransformer` (with `TODO-VERIFY` CKD `bu` & WHO pregnancy guards), `FilterFeatureSelector`, P4.5 `reports/audit/leakage_<key>.json` reports, 5-seed TPE Optuna log-loss tuning, OOF Platt calibration (`isotonic` guarded to `n >= 1000`), 3 operating points (`F2`, `Sens>=0.90`, `DCA` band), pre-registered 1-SE selections, versioned `models/<key>/v2.5.1/` bundles, Nadeau–Bengio paired tests, learning curves, honest `INSUFFICIENT_EVIDENCE` subgroup reporting, and complete SMOTE calibration cost + native-NaN + small-n calibration ablation suite.

## [2.5.1] - 2026-12-07
- Added §4 canonical `src/cdss/` package namespace with Google-style docstrings, full type hints, and CLI entrypoints (`cdss.cli`), retaining `react_app/` + `ml_pipeline/` + `Interpretable-CDSS.exe` desktop runtime (`D-016`).
- Added §4 YAML hierarchies (`configs/datasets/*.yaml`, `configs/models/*.yaml`), `configs/canonical_schema.yaml` (§3.6), `Dockerfile`, versioned model directories (`models/<disease>/v2.5.0/`), `docs/VERSION`, and updated `Makefile` (`setup | data | train | explain | evaluate | app | test | check | docs | docs-check | all`).
- Achieved >=85% test coverage across `src/cdss/`, plus zero `ruff`, `black`, and `mypy` errors.

## [2.5.0] - 2026-12-07
- Completed §1–§3 alignment: `L1–L11` traceability, plug-in adapters/modules, Clinical Expectation & Too-Good-to-Be-True audits, Heart Failure temporal-leakage/parsimony/CPK ablations, Diabetes GroupKFold + prior-shift adjustment, CKD cleaning logs + soft-signal ablations, ED Triage `[SYNTHETIC]` group-aware audit, MIMIC-IV demo relational adapter, and CPU-only Windows `.exe`.
