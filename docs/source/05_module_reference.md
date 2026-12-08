# Module Reference & Phased Execution Status Table (`docs/source/05_module_reference.md`)

**System Version:** Interpretable-CDSS (`docs/VERSION`: `2.5.1`)  
**Scope:** §6 Phased Implementation Status Tracker (`P0`–`P7`) + Canonical `src/cdss/` Module Inventory

---

## 1. Phase Execution Status (`P0`–`P7`)

| Phase ID | Title & Gate | Checklist Items Completed | Status | Verified Artifact / Evidence |
| :--- | :--- | :--- | :---: | :--- |
| **P0** | **Scaffold, Environment, Tooling (`GATE G0`)** | Repository layout §4, `pyproject.toml`, `Makefile`, `.pre-commit-config.yaml`, `.gitignore`, Pydantic `config.py`, `seeds.py`, zero-PII `logging_utils.py`, `cli.py`, `tools/build_docx.py` generating `docs/CDSS_Project_Documentation.docx`, `make check` (`ruff`, `black`, `mypy`, `pytest >= 85%`) | **Done** | `docs/CDSS_Project_Documentation.docx`, [`scripts/make_pipeline.py`](../../scripts/make_pipeline.py) |
| **P1** | **Data Discovery & Provenance (`GATE G1`)** | SHA-256 verification on `data/raw/`, schema reconciliation vs §3, ED synthetic forensics (`222 -> 4,000`), dedicated `data_cards/*.md`, `reports/tables/profile_<key>.csv`, `reports/figures/data_missingness_overview.png`, `docs/source/03_datasets.md` | **Done** | [`docs/source/03_datasets.md`](03_datasets.md), `reports/tables/profile_*.csv` |
| **P2** | **Canonical Schema & Dataset Adapters (`GATE G2`)** | Pydantic `FeatureSpec` in `cdss/data/schema.py`, self-registering `cdss.data.registry.load(key)`, deterministic logged cleaners saving `reports/tables/cleaning_<key>.json`, Pandera validation + Compliance Gate (`Nazar 2026`), Hypothesis idempotency/corruption tests | **Done** | `reports/tables/cleaning_*.json`, [`src/cdss/data/registry.py`](../../src/cdss/data/registry.py) |
| **P3** | **Splitting Strategy & Leakage Guards** | `make_cv(dataset)` with Nested/Repeated CV + duplicate-group / lineage `StratifiedGroupKFold`, leakage tests (zero overlap, HF `time` absent), split diagnostics exported to `reports/tables/splits_<key>.csv` | **Done** | `reports/tables/splits_*.csv`, [`src/cdss/data/splits.py`](../../src/cdss/data/splits.py) |
| **P4 & P4.5** | **Leakage-Free Feature Pipeline & Audit (`GATE G3`)** | Fold-fitted `FoldMissingnessIndicator`, `LiLowMissingnessFilter`, per-column `IQRWinsorizer` (disabled on extreme clinical markers `creatinine_phosphokinase`, `serum_creatinine`, `sc`, `bgr`), guarded `ClinicalDerivedTransformer` (HF eGFR allowed, CKD eGFR & ambiguous `bu` refused), `FilterFeatureSelector`, P4.5 automated audit (`univariate`, `permutation`, `contamination`, `duplicate`) | **Done** | `reports/audit/leakage_<key>.json`, [`src/cdss/features/pipelines.py`](../../src/cdss/features/pipelines.py) |
| **P5** | **Multi-Seed Modelling, Optuna & Bundles** | `dummy`, `hf_parsimony`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`, `xgb`, `catboost`, `mlp`; `TPESampler` Optuna inner-CV log-loss tuning (`MedianPruner`); inner-CV Platt sigmoid calibration; 3 operating points (`F2`, `Sens>=0.90`, `DCA` range); 5-seed nested/group CV + 2000-bootstrap CIs; pre-registered 1-SE selection rule; reproducible `v2.5.1` bundles | **Done** | `reports/metrics/p5_model_selection.json`, `models/<key>/v2.5.1/` |
| **P6** | **Predictive Evaluation, Stats & Ablations (`GATE G4`)** | Hand-computed unit tests (`AUPRC`, `Brier`, `ECE`, `F2`, `Nadeau-Bengio`), learning curves, honest `sex`/`age` subgroup audit with `INSUFFICIENT_EVIDENCE` power guards, complete ablation grid (Indicators, Native-NaN, IQR Winsorization, Train-Fold SMOTE/Borderline-SMOTE calibration cost, Small-N Isotonic vs Sigmoid, Li-2025 filter, HF `time` leak, CKD no-renal) | **Done** | `reports/tables/p6_*.csv`, `reports/figures/p6_*.png`, [`src/cdss/eval/ablations.py`](../../src/cdss/eval/ablations.py) |
| **P7** | **Explainability Engine, Verification, Faithfulness, Sparsity, Stability & Latency (`GATE G5`)** | Dual TreeSHAP (`tree_path_dependent` + `interventional`, additivity `<= 1e-6`), global Bar/Beeswarm/Dependence PNGs, `\|rho\| > 0.80` cluster grouping + Ortigossa caveats, LIME 20-repeat stability + EBM + tri-explainer Spearman/Kendall/Top-3 agreement, clinical-expectation concordance % preserving `REVIEW_NEEDED`, depth-<=4 CART verification (`accuracy`, `AUROC`, leaf coverage, non-CP-Net disclaimer), deletion/insertion AUC faithfulness, bounded perturbation stability, 80%-mass Sparsity Index, EN/UR deterministic templates (`Clinician`/`Patient`/`Auditor`), 1,000-patient CPU latency (`p95 <= 50 ms`), 12 worked examples | **Done** | `reports/metrics/p7_explainability_summary.json`, `reports/metrics/p7_worked_examples.json`, `reports/figures/*_shap_*.png` |

---

## 2. Canonical `src/cdss/` Package Inventory (§4)

- **`cdss.config`, `cdss.seeds`, `cdss.logging_utils`, `cdss.cli`:** Config-first Pydantic validation, deterministic seeds, zero-PII logging, CLI dispatcher (`data|train|explain|evaluate|report|app|check-config`).
- **`cdss.data.*`:** `registry`, `schema` (`FeatureSpec`), `cleaning`, `validation`, `splits` (`make_cv`), `provenance`, plus `adapters/{base,heart_failure,diabetes_early,ckd,ed_triage,mimic_demo}`.
- **`cdss.features.*`:** `missingness`, `outliers`, `clinical_derived` (sex-guarded CKD-EPI), `selection`, `text_cc`, `pipelines`.
- **`cdss.models.*`:** `baselines`, `trees`, `tuning`, `calibration` (prior-shift logit adjustment), `thresholds`, `train`, `bundle`.
- **`cdss.explain.*`:** `shap_engine`, `lime_engine`, `ebm_native`, `surrogate_rules`, `narrative`, `faithfulness`, `stability`, `sparsity`, `agreement`, `sanity`, `p7_runner`.
- **`cdss.evidence.*`, `cdss.governance.*`, `cdss.eval.*`, `cdss.interop.*`, `cdss.app.*`:** Offline BM25/TF-IDF cards, GORE ER/SR & FIXAIH checklist, SHA-256 hash chain, kill-switch, calibration/DCA/robustness/bias/latency/reporting, FHIR R4/ICD-10, and EN/Urdu localization.
