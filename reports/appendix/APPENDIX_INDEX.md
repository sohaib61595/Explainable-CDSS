# FYP Handover Results Appendix Index (`reports/appendix/`, P13 / GATE G9)

> **RESEARCH PROTOTYPE ONLY — NOT A CERTIFIED MEDICAL DEVICE (§9).**
> Any table or figure referencing the 4,000-row ED triage cohort is **SYNTHETIC/AUGMENTED**
> and MUST NOT be quoted as clinical efficacy evidence.

- Curated CSV tables copied: **21** (`appendix_tables_index.csv`)
- Curated PNG figures copied: **35** (`appendix_figures_index.csv`)
- Host profile: `Windows-11-10.0.26300-SP0`, `12` logical CPUs, RAM `7.41` GB, GPU required: `False`

## FYP Chapter Drop-In Guide

| FYP Chapter | Primary Repository / Appendix Artifacts | Key Points |
| :--- | :--- | :--- |
| **Methodology** | `splits_*.csv; cleaning_*.json; configs/canonical_schema.yaml; docs/source/02_literature_basis.md` | Disjoint-cohort design (D-004), leakage deny-lists, RepeatedStratifiedKFold & StratifiedGroupKFold. |
| **Implementation** | `src/cdss/*; app_*.png; docs/source/04_requirements_and_governance.md; docs/source/05_module_reference.md` | Modular DatasetAdapter + 9-page offline Streamlit app + FastAPI/React .exe + HL7 FHIR R4 serializer. |
| **Results** | `p5_*.csv; p6_*.csv; p7_*.csv; p10_*.png; roc_*.png; calibration_*.png; dca_*.png` | Honest nested-CV AUROC/AUPRC/Brier/ECE, 1-SE model selection, DCA utility, TreeSHAP/LIME/EBM audits. |
| **Discussion** | `robustness_prior_shift.csv; robustness_model_family_spread.csv; governance_proxies.json` | Diabetes prevalence shift correction, CKD circularity audit, HF `time` leakage contrast, ER/SR proxies. |
| **Limitations** | `robustness_limitations.csv; docs/source/09_regulatory_disclaimer.md; docs/source/10_open_questions.md` | Single-centre HF, hospital-sample Diabetes, India/Bangladesh cohorts, synthetic ED [SYNTHETIC], no external validation. |
| **Future Work** | `docs/source/08_future_work.md` | Qazi (2026) FL/DP, Khan (2024) CP-Net, prospective usability study, HAAZIQ/local BHU data, survival analysis, bias & Urdu UX. |
