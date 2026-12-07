# Module Reference & Phased Execution Status Table (`docs/source/05_module_reference.md`)

**System Version:** Interpretable-CDSS (`docs/VERSION`: `2.5.1`)  
**Scope:** §6 Phased Implementation Status Tracker (`P0`–`P3`) + Canonical `src/cdss/` Module Inventory

---

## 1. Phase Execution Status (`P0`–`P3`)

| Phase ID | Title & Gate | Checklist Items Completed | Status | Verified Artifact / Evidence |
| :--- | :--- | :--- | :---: | :--- |
| **P0** | **Scaffold, Environment, Tooling (`GATE G0`)** | Repository layout §4, `pyproject.toml`, `Makefile`, `.pre-commit-config.yaml`, `.gitignore`, Pydantic `config.py`, `seeds.py`, zero-PII `logging_utils.py`, `cli.py`, `tools/build_docx.py` generating `docs/CDSS_Project_Documentation.docx`, `make check` (`ruff`, `black`, `mypy`, `pytest >= 85%`) | **Done** | `docs/CDSS_Project_Documentation.docx`, [`scripts/make_pipeline.py`](../../scripts/make_pipeline.py) |
| **P1** | **Data Discovery & Provenance (`GATE G1`)** | SHA-256 verification on `data/raw/`, schema reconciliation vs §3, ED synthetic forensics (`222 -> 4,000`), dedicated `data_cards/*.md`, `reports/tables/profile_<key>.csv`, `reports/figures/data_missingness_overview.png`, `docs/source/03_datasets.md` | **Done** | [`docs/source/03_datasets.md`](03_datasets.md), `reports/tables/profile_*.csv` |
| **P2** | **Canonical Schema & Dataset Adapters (`GATE G2`)** | Pydantic `FeatureSpec` in `cdss/data/schema.py`, self-registering `cdss.data.registry.load(key)`, deterministic logged cleaners saving `reports/tables/cleaning_<key>.json`, Pandera validation + Compliance Gate (`Nazar 2026`), Hypothesis idempotency/corruption tests | **Done** | `reports/tables/cleaning_*.json`, [`src/cdss/data/registry.py`](../../src/cdss/data/registry.py) |
| **P3** | **Splitting Strategy & Leakage Guards** | `make_cv(dataset)` with Nested/Repeated CV + duplicate-group / lineage `StratifiedGroupKFold`, leakage tests (zero overlap, HF `time` absent), split diagnostics exported to `reports/tables/splits_<key>.csv` | **Done** | `reports/tables/splits_*.csv`, [`src/cdss/data/splits.py`](../../src/cdss/data/splits.py) |

---

## 2. Canonical `src/cdss/` Package Inventory (§4)

- **`cdss.config`, `cdss.seeds`, `cdss.logging_utils`, `cdss.cli`:** Config-first Pydantic validation, deterministic seeds, zero-PII logging, CLI dispatcher (`data|train|explain|evaluate|report|app|check-config`).
- **`cdss.data.*`:** `registry`, `schema` (`FeatureSpec`), `cleaning`, `validation`, `splits` (`make_cv`), `provenance`, plus `adapters/{base,heart_failure,diabetes_early,ckd,ed_triage,mimic_demo}`.
- **`cdss.features.*`:** `missingness`, `outliers`, `clinical_derived` (sex-guarded CKD-EPI), `selection`, `text_cc`, `pipelines`.
- **`cdss.models.*`:** `baselines`, `trees`, `tuning`, `calibration` (prior-shift logit adjustment), `thresholds`, `train`, `bundle`.
- **`cdss.explain.*`:** `shap_engine`, `lime_engine`, `ebm_native`, `surrogate_rules`, `narrative`, `faithfulness`, `stability`, `sparsity`, `agreement`, `sanity`.
- **`cdss.evidence.*`, `cdss.governance.*`, `cdss.eval.*`, `cdss.interop.*`, `cdss.app.*`:** Offline BM25/TF-IDF cards, GORE ER/SR & FIXAIH checklist, SHA-256 hash chain, kill-switch, calibration/DCA/robustness/bias/latency/reporting, FHIR R4/ICD-10, and EN/Urdu localization.
