# Chapter 2 Literature Basis & Requirements Traceability (`docs/source/02_literature_basis.md`)

> **Project Context:** Medical ML models are accurate but opaque; clinicians cannot ethically or legally act on unexplained risk scores. In Pakistan's primary care, resource constraints (high patient-to-physician ratios, limited diagnostics, commodity hardware) make heavy deep-learning stacks impractical.  
> **Core Thesis:** A clean, modular, leakage-free, calibrated, lightweight tree-ensemble CDSS with fast deterministic explanations (TreeSHAP), robustness auditing, guideline-grounded evidence, and governance-by-design delivers trustworthy, interpretable decision support at the point of care — without GPUs.

---

## 1. Literature-to-Requirement Traceability Matrix (L1–L11)

Note on citations: Per Operating Rule #1 (Zero Fabrication), study citations below follow the exact Chapter 2 author-year keys provided in the project specification. Full bibliographic metadata (DOIs, journal volume/pages) is marked `TODO-VERIFY` in [`10_open_questions.md`](file:///c:/Users/rajan/OneDrive/Desktop/cdss/docs/source/10_open_questions.md) until full PDF references are attached.

| ID | Literature Finding & Study Key | Concrete System Requirement | Implementing Code / Artifact / UI Components |
| :--- | :--- | :--- | :--- |
| **L1** | Tree ensembles (`XGBoost`/`CatBoost`/`LightGBM`) match or beat DNNs on small tabular clinical data at near-zero compute *(Chadaga 2024; Aiosa 2023; Gencer 2026; Schwarz 2025)* | Train and benchmark LightGBM, XGBoost, and CatBoost as primary models inside repeated CV; include a lightweight CPU `MLPClassifier` only as a sanity baseline; log CPU timing & select best calibrated tree model. | - `src/models/train.py`<br>- `configs/global.yaml`<br>- `reports/metrics/model_benchmark_comparison.json` |
| **L2** | Post-hoc explainers (SHAP, LIME) are complementary; TreeSHAP is exact and fast; permutation SHAP assumes feature independence *(Ortigossa 2024; Chadaga 2024)* | Use deterministic `TreeExplainer` (TreeSHAP) as primary local/global explainer; compute **LIME** (`LimeTabularExplainer`) + **EBM-native** (`ExplainableBoostingClassifier`) cross-checks and Spearman/Jaccard agreement; compute & document collinear/correlated features (`\|r\| >= 0.65`). | - `src/models/explain.py`<br>- `reports/metrics/explainer_crosscheck.json`<br>- `reports/metrics/correlation_audit.json`<br>- React `PrimaryRiskSummary.jsx` |
| **L3** | Excess high-missingness variables add noise and spurious correlation *(Li 2025)*; non-compliant/missing data collapses accuracy `0.87 -> 0.50` *(Nazar 2026)* | Run per-feature missingness audit; compare all features vs low-missingness filter (`<= 25%` null); add train-fitted `MissingIndicator` features; enforce data-compliance gate prior to inference; execute MCAR missingness stress tests (`10%, 25%, 50%, 75%`). | - `src/data/missingness.py`<br>- `src/data/preprocessing.py`<br>- `src/audit/stress_tests.py`<br>- `reports/metrics/missingness_audit.json`<br>- `reports/metrics/missingness_ablation.json`<br>- `reports/metrics/stress_test_results.json` |
| **L4** | Leakage and miscalibration are common; fit imputers on train only; avoid SMOTE when it distorts calibration; use decision-curve analysis *(Gencer 2026)* | Encapsulate all imputers/scalers/indicators inside `sklearn.pipeline.Pipeline` fitted strictly on training folds; reject default SMOTE; measure calibration slope, intercept, **ECE**, and **Brier score**; compute Net Benefit **Decision-Curve Analysis (DCA)** over thresholds `[0.05, 0.90]`. | - `src/data/preprocessing.py`<br>- `src/models/calibration_and_dca.py`<br>- `reports/metrics/all_models_summary.json`<br>- `reports/metrics/calibration_ablation.json`<br>- `reports/figures/*_calibration_dca.png` |
| **L5** | Explanations should link to clinical guidelines/evidence *(Gencer 2026 RAG over KDIGO/PubMed)* | Build an **offline deterministic evidence retriever** mapping patient-specific top SHAP drivers to curated, non-prescriptive, verified guideline cards (KDIGO 2024, ADA 2024, ESC 2021, WHO PEN 2020, ESI v4/v5). | - `src/evidence/retriever.py`<br>- `configs/evidence_cards.json`<br>- React `PrimaryRiskSummary.jsx` & `ClinicalGuidelines.jsx` |
| **L6** | Heuristic explainers lack formal guarantees; surrogate rule trees can be verified *(Khan 2024)* | Distil a shallow global/fold `DecisionTreeClassifier(max_depth=3)` surrogate; automatically verify **rule-set completeness** (100% domain coverage), **consistency** (0 pairwise leaf conflicts), and **fidelity** (decision agreement vs ensemble). Scoped surrogate verification (explicitly NOT full Coloured Petri Nets). | - `src/models/surrogate_rules.py`<br>- `reports/metrics/surrogate_verification.json`<br>- `docs/source/05_formal_rule_verification.md`<br>- React `PrimaryRiskSummary.jsx` |
| **L7** | Explainability and security must be engineered as requirements (GORE, use-cases, aspect-oriented privacy, fault-tree) with Explainability Rate / Security Rate *(Nazar 2026)* | Document GORE goals, clinical use-cases, and Fault Tree Analysis; implement aspect-oriented PII redaction decorator/filter; render **role-specific explanation views** (`Clinician`, `CHW/Nurse`, `Patient`); compute project-defined **ER / SR** proxies from test & metric runs. | - `src/audit/privacy_aspect.py`<br>- `src/audit/governance_metrics.py`<br>- `docs/source/04_requirements_and_governance.md`<br>- `reports/metrics/governance_proxies.json`<br>- React Role Switcher in `Header.jsx` |
| **L8** | ML audits show projects neglect risk management, care labels, kill-switches, bias testing; noise-perturbation stability matters *(Schwarz 2025)* | Publish Model Card + **"AI Care Label"**; implement automatic & manual **Kill-Switch / Safe Fallback** mode; run **Subgroup Bias Audits** (Sex, Age cohorts); run **Gaussian Noise Perturbation** stability tests; complete Schwarz self-audit checklist. | - `src/audit/kill_switch.py`<br>- `src/audit/robustness_and_bias.py`<br>- `reports/metrics/subgroup_bias_audit.json`<br>- `reports/metrics/noise_robustness.json`<br>- React `AboutModel.jsx` |
| **L9** | FIXAIH: data quality, transparency, interpretability-by-design, stakeholder education, regulatory compliance, continuous real-world evaluation *(Alghamdi 2025)* | Embed the six FIXAIH guidelines checklist directly into governance documentation AND into the application's dedicated **"About This Model & Governance"** page. | - `docs/source/04_requirements_and_governance.md`<br>- React `AboutModel.jsx` |
| **L10** | Federated / differential-privacy learning preserves privacy across institutions *(Qazi 2026)* | **Explicitly out of scope for implementation** (requires multi-site infrastructure and GPU compute outside rural BHU laptop constraints). Documented solely as **Future Work**. | - This document (§2)<br>- `docs/source/07_decision_log.md`<br>- `docs/source/04_requirements_and_governance.md` |
| **L11** | Multi-disease, ICD-10 trajectory, SHAP waterfall/beeswarm UX for GPs *(Aiosa 2023)* | Deliver unified multi-disease risk panel (CKD, T2D, Heart Failure, ED Triage Acuity), generate **global SHAP beeswarm** plots + interactive **local SHAP waterfall** breakdown, and display **optional reference ICD-10 codes** (`N18.9`, `E11.9`, `I50.9`, `R57.9`). | - `src/models/explain.py` & `reports/figures/*_beeswarm.png`<br>- `ml_pipeline/cdss_engine.py`<br>- React `PrimaryRiskSummary.jsx` & `AllDiseasesOverview.jsx` |

---

## 2. Scope Boundary: Federated & Differential Privacy Learning (L10)

Per **L10 (Qazi 2026)**, cross-institutional Federated Learning (FL) and Differential Privacy (DP) require:
- Synchronized multi-hospital EHR nodes across geographically distributed centers;
- Orchestration servers and typically GPU-accelerated training infrastructure;
- Multi-site IRB approvals and standardized HL7 FHIR aggregation endpoints.

Because the thesis targets **offline, single-clinic / BHU deployment on CPU-only commodity hardware with zero cloud dependency**, FL/DP is deliberately excluded from the executable implementation and documented exclusively as a future institutional-scaling direction once multi-site data partnerships are established.

---

## 3. Methodological Boundary: Formal Verification Scope (L6)

Per **L6 (Khan 2024)**, neural and heuristic explainers provide no structural guarantees. Rather than implementing full Coloured Petri Nets (which require domain-wide temporal state-space modeling beyond static primary-care tabular screening), this prototype implements a **scoped, tractable surrogate verification framework**:
1. Training a bounded shallow decision tree ($d_{\max} \le 3$) on training-fold covariates to approximate the primary gradient-boosted tree ensemble;
2. Exhaustively verifying **completeness** (partition coverage across the input bounding hyperbox = 100%), **consistency** (disjoint path intervals preventing contradictory label assignments = 0 conflicts), and **out-of-fold fidelity** against the primary ensemble.


---

## Scope & Architecture Alignment Trace (§2.1, §2.2, §2.3)

- **L1–L4 & §2.1 Static Point-of-Care Design (`D-001`–`D-004`):** All four datasets verified as disjoint point-of-care tabular snapshots (`triage.csv` has 4,000 unique `stay_id` values); zero temporal fabrication; zero SMOTE; `ClinicalExpectationAudit` (`§6 P7.6`) and `TooGoodToBeTrueAudit` (`§6 P4.5`) operationalized across every dataset.
- **L5 & §2.3 Offline Hybrid Retrieval (`D-007`):** Upgraded `src/evidence/retriever.py` (`OfflineEvidenceRetriever`) to combine `rank_bm25.BM25Okapi`, `TfidfVectorizer`, and SHAP driver tag overlap without downloading external embeddings/FAISS indices.
- **L6–L11 & §2.2 Plug-In Modules (`D-005`–`D-006`):** Standardized `ConfigDrivenDiseaseAdapter` (`src/core/adapter.py`), `ModelSpec` (`src/core/model_spec.py`), `DiseaseModule` (`src/core/disease_module.py`), auto-discovery registry (`src/adapters/registry.py`), `/api/adapters` endpoint, and metadata-driven dynamic EN/UR intake forms in `PatientIntake.jsx`.
