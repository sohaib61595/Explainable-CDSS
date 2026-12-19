# Chapter 1: Project Overview, Scope & Status Dashboard (`docs/source/01_overview.md`, §7.3)

> **Safety Notice (§9):** Interpretable Clinical Decision Support System (CDSS) is an offline, CPU-only academic **research prototype — not a certified medical device**. Risk estimates, explanations, and guideline pointers support clinician judgment without issuing autonomous diagnoses or treatment prescriptions.

## 1.1 Scope & Core Objectives

Resource-constrained primary care facilities and Basic Health Units (BHUs) in Pakistan frequently operate on commodity laptops without GPUs, paid Application Programming Interfaces (APIs), or reliable cloud connectivity. This project implements a modular, leakage-free, calibrated, and explainable tree-ensemble CDSS panel across four disjoint retrospective tabular cohorts:

1. **Heart Failure Mortality (`heart_failure`, `n = 299`):** Faisalabad Institute of Cardiology & Allied Hospital, Punjab, Pakistan (2015). **Only locally collected Pakistani cohort.** Follow-up duration (`time`) is excluded from deployable models due to outcome leakage.
2. **Early-Stage Diabetes Screening (`diabetes_early`, `n = 520`):** Sylhet Diabetes Hospital, Bangladesh (`~61.5%` hospital-sample prevalence). Requires optional Bayes prior-shift adjustment for lower-prevalence primary care.
3. **Chronic Kidney Disease (`ckd`, `n = 400`):** Apollo Hospitals, Tamil Nadu, India (2015). Exhibits near-separable label circularity from direct renal markers (`sc`, `bu`, `sg`, `al`, `su`), audited via ablation.
4. **Emergency Department Triage Acuity (`ed_triage`, `4,000` rows, `[SYNTHETIC]`):** Augmented expansion from `222` original US MIMIC-IV-ED demo stays. Used strictly for pipeline, UI queue, and latency testing — **never** cited as clinical efficacy.

Because zero patient identifiers overlap across these cohorts, the system deliberately trains **independent per-disease models behind one shared intake UI** (`D-004`), rather than pooling disjoint tables into an invalid joint multi-label dataset.

## 1.2 Key Abbreviations (Defined on First Use)

| Abbreviation | Full Term |
| :--- | :--- |
| **AUROC / AUPRC** | Area Under the Receiver Operating Characteristic / Precision-Recall Curve |
| **BHU** | Basic Health Unit (Pakistani primary care facility) |
| **CART** | Classification and Regression Tree |
| **CDSS** | Clinical Decision Support System |
| **CKD** | Chronic Kidney Disease |
| **DCA** | Decision-Curve Analysis (Net Benefit vs. treat-all / treat-none) |
| **EBM** | Explainable Boosting Machine (`InterpretML`) |
| **ECE** | Expected Calibration Error |
| **ED / ESI** | Emergency Department / Emergency Severity Index (1 = highest acuity, 5 = lowest) |
| **ER / SR** | Project-defined Explainability Rate / Security Rate proxies (`Nazar 2026`) |
| **FHIR R4** | Fast Healthcare Interoperability Resources Release 4 (`HL7`) |
| **FIXAIH** | Framework for Interpretability & Explainability in AI for Healthcare (`Alghamdi 2025`) |
| **GORE** | Goal-Oriented Requirements Engineering |
| **IQR** | Interquartile Range |
| **LIME** | Local Interpretable Model-Agnostic Explanations |
| **MCAR** | Missing Completely At Random |
| **OOD / OOF** | Out-of-Distribution / Out-of-Fold |
| **RTL** | Right-to-Left layout (used for Urdu `ur.yaml`) |
| **SHAP** | SHapley Additive exPlanations (`TreeSHAP`) |

## 1.3 Phased Execution Status Dashboard (`P0`–`P13`)

| Phase | Gate | Status | Key Artifact |
| :--- | :---: | :---: | :--- |
| P0 Scaffold & Tooling | `G0` | Done | `pyproject.toml`, `Makefile`, `src/cdss/`, `tools/build_docx.py` |
| P1 Data Discovery & Provenance | `G1` | Done | `data_cards/*.md`, `reports/tables/profile_*.csv` |
| P2 Schema & Plug-In Adapters | `G2` | Done | `src/cdss/data/{schema,cleaning,validation,registry}.py` |
| P3 Splitting & Leakage Guards | — | Done | `src/cdss/data/splits.py`, `reports/tables/splits_*.csv` |
| P4 / P4.5 Feature Pipeline & Audit | `G3` | Done | `src/cdss/features/*`, `reports/audit/leakage_*.json` |
| P5 Multi-Seed Modelling & 1-SE | — | Done | `models/<key>/v2.5.1/`, `reports/metrics/runs/*.json` |
| P6 Predictive Eval & Ablations | `G4` | Done | `reports/metrics/p6_ablations.json`, `reports/figures/p6_*.png` |
| P7 Explainability Engine | `G5` | Done | `src/cdss/explain/*`, `reports/metrics/p7_explainability_summary.json` |
| P8 Offline Evidence Grounding | — | Done | `src/cdss/evidence/kb/*.yaml`, `reports/tables/p8_spot_check_table.csv` |
| P9 Governance & Auditability | `G6` | Done | `src/cdss/governance/*`, `reports/figures/p9_fault_tree.png` |
| P10 Robustness & Stress Tests | — | Done | `reports/tables/robustness_*.csv`, `reports/figures/p10_*.png` |
| P11 9-Page Streamlit + FHIR R4 | `G7` | Done | `src/cdss/app/streamlit_app.py`, `reports/figures/app_*.png` |
| P12 QA Pyramid & Packaging | `G8` | Done | `CITATION.cff`, `Dockerfile`, `tests/test_p12_qa_and_determinism.py` |
| P13 Handover, Appendices & PDF | `G9` | Done | `reports/appendix/`, `docs/CDSS_Project_Documentation.{docx,pdf}` |

![Streamlit Home & Disclaimer page showing the disjoint-cohort panel overview (Heart Failure, Early-Stage Diabetes, CKD, and SYNTHETIC ED Triage); no model CV run; UI screenshot](../../reports/figures/app_home.png)
