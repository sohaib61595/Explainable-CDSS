# Chapter 4: System Architecture & Deployment (`docs/source/04_architecture.md`, §7.3)

## 4.1 Dataset-Agnostic Plug-In Architecture (`D-005`, `D-006`)

Core runtime code never branches on hardcoded disease names. Adding a new disease requires adding one adapter class under `src/cdss/data/adapters/` and one YAML specification under `configs/datasets/`, auto-discovered by `src/cdss/data/registry.py`.

```text
Raw CSV / Relational Tables (data/raw/<key>/, immutable, SHA-256 verified)
   |
   v
DatasetAdapter (load_raw -> clean -> to_canonical -> target -> FeatureSpec -> deny-list)
   |
   v
Compliance Gate (validation.py + schema.py unit-suspicion check) --[FAIL]--> Kill-Switch Fallback
   |
   v
make_cv(dataset) (RepeatedStratifiedKFold / StratifiedGroupKFold; zero group overlap)
   |
   v
Fold-Fitted Feature Pipeline (MissingnessIndicator -> IQRWinsorizer -> Imputer -> ClinicalDerived)
   |
   v
Model + Inner-CV Platt Calibrator + Thresholds (F2, Sens>=0.90, DCA) -> models/<key>/v2.5.1/
   |
   +--> Explainability (TreeSHAP + LIME + EBM + CART Surrogate + EN/UR Narrative)
   +--> Evidence Grounding (BM25 + TF-IDF offline YAML guideline cards)
   +--> Governance (Aspect PII redaction + SHA-256 Audit Chain + Model Cards / Care Labels)
   +--> Interop & UI (FHIR R4 RiskAssessment | 9-page Streamlit :8501 | FastAPI+React .exe :8000)
```

## 4.2 Module Dependency Map (`src/cdss/`)

| Layer | Package | Primary Responsibility | Depends On |
| :--- | :--- | :--- | :--- |
| Foundation | `cdss.{config,seeds,logging_utils,cli}` | Pydantic YAML config, deterministic seeds, zero-PII JSON logging, CLI | stdlib, `pydantic`, `pyyaml` |
| Data | `cdss.data.*` & `adapters/*` | Canonical `FeatureSpec`, cleaning, Pandera compliance gate, splits, SHA-256 | Foundation |
| Features | `cdss.features.*` | Train-fold indicators, guarded winsorization, `ClinicalDerived`, filter selection | Data |
| Models | `cdss.models.*` | Baselines, GBDT/MLP estimators, Optuna tuning, Platt calibration, prior-shift, bundles | Features |
| Explainability | `cdss.explain.*` | TreeSHAP, LIME, EBM, CART rule verification, faithfulness, stability, sparsity, EN/UR | Models |
| Evidence | `cdss.evidence.*` | Offline YAML cards (`<=40`-word paraphrases + stubs), BM25/TF-IDF driver retriever | Foundation |
| Governance | `cdss.governance.*` | GORE requirements, role redaction, hash-chained audit JSONL, kill-switch, FTA | Foundation, Eval |
| Evaluation | `cdss.eval.*` | Metrics, bootstrap CIs, DCA, Nadeau–Bengio, fairness, robustness, latency, handover | Models, Explain |
| Interop & UI | `cdss.interop.*`, `cdss.app.*` | HL7 FHIR R4 serializer, ICD-10 hints, EN/UR RTL 9-page Streamlit app | Governance, Evidence |

## 4.3 Dual Offline CPU-Only Deployment Topology

The repository ships three offline CPU-only run paths without GPU or cloud API requirements (`D-016`, `D-022`):

| Deployment Target | Port / Binary | Primary Audience | Status on Windows Host |
| :--- | :--- | :--- | :--- |
| **9-Page Streamlit Workspace (`P11`)** | `http://127.0.0.1:8501` | Supervisors, researchers, clinical demo (`AppTest` verified) | Executed & screenshot-verified |
| **FastAPI + React Desktop `.exe`** | `127.0.0.1:8000` / `dist/Interpretable-CDSS/Interpretable-CDSS.exe` | Standalone Windows clinic workstation (Edge WebView2) | Built & verified (`3696a5b`) |
| **CPU-Only Docker Container (`Dockerfile`)** | Exposes `8501` (Streamlit) and `8000` (FastAPI) | Portable Linux/container deployment | Statically checked (`docker` CLI absent on host) |

## 4.4 Measured Host Runtime & Latency Profile

Measured via `src/cdss/eval/handover.py` (`reports/metrics/p12_hardware_profile.json`): `Windows-11-10.0.26300-SP0`, `AMD64 Family 25 Model 80 Stepping 0, AuthenticAMD`, `12` logical CPUs, `7.41` GB RAM, Python `3.13.14`, idle RSS `173.64` MB, **`gpu_required: false`**.

![Streamlit Patient Assessment page showing schema-driven shared patient-context intake controls; no CV run; UI screenshot](../../reports/figures/app_assessment.png)

![Fault-Tree Analysis diagram mapping top clinical CDSS hazards to automated mitigations and tests; governance architecture artifact; non-SYNTHETIC](../../reports/figures/p9_fault_tree.png)
