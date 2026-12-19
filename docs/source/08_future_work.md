# Chapter 8: End-to-End Traceability Matrix & Future Work (`docs/source/08_future_work.md`, P13 / GATE G9)

> **Release Context:** Documentation handover version `v1.0.0` (runtime model bundles `v2.5.1`).  
> **Safety Boundary (§9):** Research prototype only — not a certified medical device. All ED Triage metrics are derived from a synthetic/augmented 4,000-row expansion of 222 MIMIC-IV-ED demo stays (`[SYNTHETIC]`) and are **never** cited as clinical efficacy.

---

## 1. End-to-End Traceability Matrix (`L#` -> `D-#` -> Code -> Test -> Metric / Figure)

| Lit ID | Finding / Requirement | Decisions | Core Code Module(s) | Automated Verification Test(s) | Key Executed Metric / Figure Artifact |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **L1** | Tree ensembles (`LGBM`/`XGB`/`CatBoost`) match or beat DNNs on small tabular clinical data at low CPU compute | `D-003`, `D-018`, `D-019` | `src/cdss/models/p5_trainer.py`, `src/cdss/models/trees.py`, `src/cdss/models/baselines.py` | `tests/test_p4_to_p6_gates.py`, `tests/test_p12_qa_and_determinism.py` | `reports/tables/p5_model_comparison.csv`, `reports/metrics/p5_summary.json`, `reports/figures/p5_roc_*.png` |
| **L2** | Complementary post-hoc explainers; TreeSHAP exactness, correlation clusters, LIME/EBM cross-checks | `D-002`, `D-020` | `src/cdss/explain/shap_engine.py`, `lime_engine.py`, `ebm_native.py`, `agreement.py`, `sanity.py` | `tests/test_p7_explainability.py` | `reports/metrics/p7_explainability_summary.json`, `reports/tables/p7_*.csv`, `reports/figures/p7_*.png` |
| **L3** | High-missingness filtering (`Li 2025`) & compliance gate stress testing (`Nazar 2026`) | `D-009`, `D-017`, `D-021` | `src/cdss/features/missingness.py`, `src/cdss/data/validation.py`, `src/cdss/eval/robustness.py` | `tests/test_p0_p3_gates.py`, `tests/test_p10_robustness.py` | `reports/tables/robustness_missingness.csv`, `reports/figures/p10_missingness_stress.png`, `reports/tables/cleaning_*.json` |
| **L4** | Train-fold-only pipelines, no default SMOTE, Platt calibration, DCA & prior-shift adjustment (`Gencer 2026`) | `D-001`, `D-017`, `D-018`, `D-019`, `D-021` | `src/cdss/features/pipelines.py`, `src/cdss/models/calibration.py`, `src/cdss/eval/dca.py`, `src/cdss/eval/robustness.py` | `tests/test_p4_to_p6_gates.py`, `tests/test_p10_robustness.py`, `tests/test_p12_qa_and_determinism.py` | `reports/tables/robustness_prior_shift.csv`, `reports/figures/p10_prior_shift_calibration.png`, `reports/figures/*_calibration_dca.png` |
| **L5** | Offline guideline evidence grounding linked to local SHAP drivers | `D-007` | `src/cdss/evidence/retriever.py`, `src/cdss/evidence/kb/*.yaml` | `tests/test_p8_p9_governance.py` | `reports/metrics/p8_evidence_eval.json`, `reports/tables/p8_evidence_spotcheck.csv` |
| **L6** | Scoped surrogate rule-tree completeness, consistency & fidelity verification (`Khan 2024`) | `D-012`, `D-020` | `src/cdss/explain/surrogate_rules.py` | `tests/test_p7_explainability.py`, `tests/test_end_to_end_cdss.py` | `reports/metrics/surrogate_verification.json`, `docs/source/05_formal_rule_verification.md` |
| **L7** | GORE requirements, role views, aspect PII redaction, SHA-256 audit chain & ER/SR proxies (`Nazar 2026`) | `D-013`, `D-022` | `src/cdss/governance/requirements.py`, `roles.py`, `audit_log.py`, `src/cdss/app/streamlit_app.py` | `tests/test_p8_p9_governance.py`, `tests/test_p11_streamlit_app.py` | `reports/metrics/governance_proxies.json`, `docs/source/04_requirements_and_governance.md`, `reports/figures/app_audit_log.png` |
| **L8** | Model cards, AI Care Labels, kill-switch fallback, unit-error checks, noise & subgroup audits (`Schwarz 2025`) | `D-014`, `D-021`, `D-022` | `src/cdss/governance/killswitch.py`, `model_card.py`, `care_label.py`, `audit_checklist.py`, `src/cdss/data/schema.py` | `tests/test_p8_p9_governance.py`, `tests/test_p10_robustness.py`, `tests/test_p11_streamlit_app.py` | `reports/tables/robustness_unit_errors.csv`, `reports/tables/robustness_noise_summary.csv`, `reports/governance/*.json` |
| **L9** | FIXAIH six-guideline compliance checklist (`Alghamdi 2025`) | `D-014` | `src/cdss/governance/audit_checklist.py`, `src/cdss/app/streamlit_app.py` | `tests/test_p8_p9_governance.py`, `tests/test_p11_streamlit_app.py` | `docs/source/04_requirements_and_governance.md`, `reports/figures/app_model_cards.png` |
| **L10** | Federated & Differential-Privacy multi-site learning (`Qazi 2026`) | `ADR-007` | Out of scope for implementation (documented solely as Future Work) | Scope boundary verified in `docs/source/02_literature_basis.md` | Section §2.1 below |
| **L11** | Multi-disease disjoint panel, ICD-10 hints, FHIR R4 export, EN/UR UX (`Aiosa 2023`) | `D-004`, `D-005`, `D-006`, `D-015`, `D-016`, `D-022` | `src/cdss/interop/fhir.py`, `src/cdss/app/components.py`, `pages.py`, `streamlit_app.py`, `i18n/{en,ur}.yaml` | `tests/test_p11_streamlit_app.py`, `tests/test_api.py` | `reports/figures/app_home.png`, `reports/figures/app_assessment.png`, `reports/figures/app_explanation.png` |

---

## 2. Future Work Roadmap (Post-FYP Handover)

### 2.1 Federated & Differential-Privacy Learning (Qazi 2026, `L10`)
This prototype deliberately operates offline on a single CPU workstation without GPU infrastructure. Extending the modular panel to multi-hospital Pakistani networks (teaching hospitals, DHQs, and BHUs) will require:
- Cross-institutional **Federated Learning (FL)** orchestration (e.g., Flower / NVFlare) over harmonized `canonical_schema.yaml` FHIR R4 endpoints;
- Formal **($\epsilon, \delta$)-Differential Privacy** accounting during federated gradient aggregation to limit membership inference on rare cohorts (`n < 500`);
- Multi-site IRB approvals and secure enclave/aggregator governance.

### 2.2 Coloured-Petri-Net (CP-Net) Formal Verification (Khan 2024, `L6`)
The current prototype implements **scoped static surrogate rule-tree verification** (depth `<= 4` CART distillation verifying partition completeness, zero pairwise rule conflict, and black-box fidelity). Future work should extend this into full **Coloured-Petri-Net (CP-Net)** state-space modeling capturing:
- Multi-step clinical workflow transitions (triage -> laboratory ordering -> re-evaluation -> referral/escalation);
- Timed concurrency safety invariants (deadlock freedom, unreachable unsafe states, bounded escalation latency).

### 2.3 Prospective Clinician Usability & Human-Factors Study
All metrics reported here are retrospective offline simulations. Before any clinical pilot, a structured prospective evaluation should measure:
- **System Usability Scale (SUS)** and NASA-TLX cognitive load across GPs, Emergency Physicians, and Lady Health Workers / CHWs;
- Automation bias rates when presenting calibrated intervals alongside deliberately misleading/ambiguous edge cases;
- Real-world override frequency and clinician feedback patterns captured in the tamper-evident SHA-256 audit chain.

### 2.4 Local Pakistani External Validation (`HAAZIQ` & BHU Cohorts)
As disclosed in the provenance caveat, **only Heart Failure (`n = 299`, Faisalabad 2015)** originates in Pakistan; Early-Stage Diabetes is from Sylhet, Bangladesh, CKD is from Apollo Hospitals, Tamil Nadu, India, and the ED cohort is a synthetic expansion of US MIMIC-IV-ED demo stays. Mandatory next steps:
- External validation and recalibration against **`HAAZIQ`** or newly IRB-approved Pakistani BHU/THQ registries;
- Replacement of the synthetic ED triage queue with prospectively collected, non-duplicated emergency department records;
- Re-estimation of regional primary-care diabetes prevalence (replacing manual slider defaults with measured district epidemiology).

### 2.5 True Survival Analysis for Heart Failure Time-to-Event Outcomes
Because follow-up duration `time` induces fatal outcome leakage in binary classification (`DEATH_EVENT`), it was excluded from deployable HF models (`D-001`, `D-018`) and reported strictly as a non-deployable inflation reference. Future modeling should formulate HF prognosis as **right-censored survival analysis** (Cox Proportional Hazards, Random Survival Forests, Gradient Boosted Survival) producing calibrated 30-day, 90-day, and 1-year survival curves with Concordance Index (C-index) and integrated Brier score.

### 2.6 Formal Intersectional Fairness & Bias Audits
Subgroup evaluations in P6 correctly flagged small cells as `INSUFFICIENT_EVIDENCE` (e.g., `HF age < 45, n = 18`). Future multi-site datasets with sufficient statistical power should evaluate:
- Intersectional error-rate disparities across `sex x age x rural/urban x socioeconomic status`;
- Equalized odds, demographic parity bounds, and subgroup calibration slopes with adequately powered CIs;
- Monitoring drift post-deployment under seasonal disease shifts.

### 2.7 Native-Speaker Urdu Clinical UX & Localization Validation
The bilingual EN/UR interface (`src/cdss/app/i18n/ur.yaml`) and RTL Streamlit layout are marked **`pending native-speaker clinician review`** (`P11`). Future work requires:
- Clinical terminology review by bilingual Pakistani physicians and CHWs ensuring accurate, culturally respectful Urdu phrasing without loss of uncertainty semantics;
- Usability testing of right-to-left (RTL) chart legibility, screen-reader accessibility, and low-literacy visual icons for patients.

### 2.8 Live HL7 FHIR R4 Schema Bundle Verification & Regulatory Clearance
- Validate exported `RiskAssessment` bundles against the official downloaded HL7 FHIR R4 JSON Schema bundle (currently offline structural checks marked `TODO-VERIFY`);
- Conduct formal regulatory review under **DRAP (Pakistan)** medical device rules, **EU AI Act** high-risk Annex III obligations, and **FDA CDS** non-device criteria before any non-research deployment.
