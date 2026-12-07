# Changelog

## [2.5.1] - 2026-12-07
- Added §4 canonical `src/cdss/` package namespace with Google-style docstrings, full type hints, and CLI entrypoints (`cdss.cli`), retaining `react_app/` + `ml_pipeline/` + `Interpretable-CDSS.exe` desktop runtime (`D-016`).
- Added §4 YAML hierarchies (`configs/datasets/*.yaml`, `configs/models/*.yaml`), `configs/canonical_schema.yaml` (§3.6), `Dockerfile`, versioned model directories (`models/<disease>/v2.5.0/`), `docs/VERSION`, and updated `Makefile` (`setup | data | train | explain | evaluate | app | test | check | docs | docs-check | all`).
- Achieved >=85% test coverage across `src/cdss/`, plus zero `ruff`, `black`, and `mypy` errors.

## [2.5.0] - 2026-12-07
- Completed §1–§3 alignment: `L1–L11` traceability, plug-in adapters/modules, Clinical Expectation & Too-Good-to-Be-True audits, Heart Failure temporal-leakage/parsimony/CPK ablations, Diabetes GroupKFold + prior-shift adjustment, CKD cleaning logs + soft-signal ablations, ED Triage `[SYNTHETIC]` group-aware audit, MIMIC-IV demo relational adapter, and CPU-only Windows `.exe`.
