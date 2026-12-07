# Interpretable-CDSS: Research Prototype (v2.5-RESEARCH)

An offline, CPU-only, leakage-free clinical decision support system engineered for primary care & Basic Health Units (BHUs) without GPUs, cloud dependencies, or paid APIs. Traced explicitly to Chapter 2 Literature Findings **L1–L11** ([`docs/source/02_literature_basis.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/02_literature_basis.md)).

> [!CAUTION]
> **RESEARCH PROTOTYPE ONLY — NOT A CERTIFIED MEDICAL DEVICE (§9)**  
> This software is an experimental academic prototype. It makes **no treatment recommendations** and no autonomous diagnostic claims; it supplies calibrated risk estimates, uncertainty intervals, local TreeSHAP explanations, formally verified surrogate rules, and non-prescriptive evidence pointers for a clinician to evaluate.

---

## 1. Quick Start: Windows Standalone Desktop Application (`.exe`)

- **Executable Path:** [`dist/Interpretable-CDSS/Interpretable-CDSS.exe`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/dist/Interpretable-CDSS/Interpretable-CDSS.exe)
- Launches a native Windows desktop window (`pywebview` / Edge WebView2) paired with an embedded FastAPI inference, XAI, evidence retrieval, and SHA-256 audit server.

---

## 2. Verified Empirical Performance (`reports/metrics/all_models_summary.json`)

Evaluated via **Repeated Stratified K-Fold CV ($5 \times 3 = 15$ independent folds)** + **1,000-resample Bootstrap 95% CIs**, zero SMOTE, and train-fold-only imputation/filtering:

| Target Condition ($N$) | Selected Primary Tree Ensemble (`L1`) | ROC-AUC [95% CI] | Brier Score [95% CI] | ECE | Accuracy | CPU Inference (ms/pt) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Chronic Kidney Disease** (400) | `LightGBM` (`L3 <=25% Filter + Ind`) | **0.9998** [0.9994–1.0] | **0.0044** [0.0011–0.0093] | 0.0123 | 0.9950 | 0.1250 ms |
| **Early-Stage Diabetes** (520) | `XGBoost` | **0.9925** [0.9866–0.9969] | **0.0297** [0.0205–0.0398] | 0.0450 | 0.9692 | 0.0974 ms |
| **Pakistan Heart Failure** (299) | `CatBoost` | **0.7967** [0.7368–0.8517] | **0.1635** [0.1415–0.1857] | 0.0621 | 0.7391 | 0.0463 ms |
| **ED Triage Acuity `[SYNTHETIC]`** (3,827; orig `n=207`) | `LightGBM` (`L3 <=25% Filter + Ind`, ungrouped naive CV) | **0.9031** `[SYNTHETIC]` *(GroupKFold: 0.7607; real n=207: 0.6621)* | **0.1344** [0.1299–0.1391] | 0.0838 | 0.8147 | 0.0135 ms |

**Governance Proxies (`L7`: [`reports/metrics/governance_proxies.json`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/reports/metrics/governance_proxies.json)):**
- Explainability Rate (`ER`) Proxy: **`0.9659`** (mean out-of-sample depth-3 surrogate fidelity **`0.9318`**; `0` rule conflicts; `1.0` domain completeness)
- Security/Privacy Rate (`SR`) Proxy: **`1.0000`** (aspect PII redaction, SHA-256 tamper detection, compliance gate)

---

## 3. Reproducible Verification & Build Commands

Run full §5 verification suite (`ruff`, `black --check`, `mypy`, `pytest` 40 tests + `>=85%` `src/cdss` coverage + artifact/doc/privacy checks):
```powershell
python scripts/make_pipeline.py check
```
Full rebuild from raw CSV data (profiling + benchmarking + training + figures + React build + tests):
```powershell
python scripts/make_pipeline.py all
```
*(A GNU [`Makefile`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/Makefile) with `setup`, `data`, `train`, `explain`, `evaluate`, `app`, `test`, `check`, `docs`, `docs-check`, `ui`, `exe`, and `all` targets alongside [`Dockerfile`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/Dockerfile) and [`CHANGELOG.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/CHANGELOG.md) is also included.)*

---

## 4. Documentation Index (`docs/source/`)

- [`00_execution_and_runtime_log.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/00_execution_and_runtime_log.md) — Chronological execution ledger, schema/architecture changes, and runtime failure/fix log.
- [`01_data_cards.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/01_data_cards.md) — Verified schemas, `L3` missingness audit, and `L2` Spearman correlation audit.
- [`02_literature_basis.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/02_literature_basis.md) — **Chapter 2 Literature Traceability Matrix (`L1`–`L11`)** & `L10` FL/DP scope boundary.
- [`02_model_card.md`](file:///c:/Users/rajan/OneDrive\Desktop\cdss/docs/source/02_model_card.md) — Model Card, **AI Care Label** (`L8`), `L1` multi-model benchmarks, `L4` calibration/DCA, `§6 P7.6` Clinical Expectation Sanity Checks, `§6 P4.5` Too-Good-to-Be-True audit, and `L8` robustness & subgroup bias audits.
- [`04_requirements_and_governance.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/04_requirements_and_governance.md) — GORE goals, Fault-Tree Analysis, `ER`/`SR` proxies (`L7`), and FIXAIH 6-guideline checklist (`L9`).
- [`05_formal_rule_verification.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/05_formal_rule_verification.md) — Scoped surrogate rule tree completeness, consistency, and fidelity verification (`L6`).
- [`07_decision_log.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/07_decision_log.md) — Engineering ADRs (`ADR-001`–`ADR-007`) & Scope/Architecture Decisions (`D-001`–`D-016`).
- [`09_regulatory_disclaimer.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/09_regulatory_disclaimer.md) — Section §9 safety boundary & compliance checklist.
- [`10_open_questions.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/10_open_questions.md) — Unverified items marked `TODO-VERIFY` (DOI completion for Ch. 2 studies, prospective BHU validation).
