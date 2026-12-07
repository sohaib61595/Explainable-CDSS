# Data Card: `mimic_demo` — MIMIC-IV Clinical Database Demo (100 Patients, ODbL 1.0)

> [!CAUTION]
> **LICENCE, DUA & MODELLING RESTRICTION (§3.5):**
> - **Source:** MIMIC-IV Clinical Database Demo (Beth Israel Deaconess Medical Center / MIT LCP, Open Data Commons Open Database License **ODbL 1.0**).
> - **Status in Workspace:** Relational tables (`patients`, `admissions`, `diagnoses_icd`, `labevents`, `d_labitems`, optional `icustays`) are **not yet present** under `data/raw/mimic_demo/` (`TODO-VERIFY`).
> - **Strict Rule:** **Do NOT train a headline clinical model on this 100-patient cohort** and **do NOT redistribute raw MIMIC CSVs**. Respect ODbL attribution and PhysioNet data usage rules at all times.

---

## 1. Architectural Role Implemented (`src/adapters/mimic_demo_adapter.py`)
Even with raw demo files absent, the relational adapter (`MimicDemoRelationalAdapter`) implements and unit-tests all four §3.5 capabilities cleanly (failing gracefully with `FileNotFoundError` when `data/raw/mimic_demo/` is unpopulated):
1. **Relational Table Loader (`load_tables`):** Validates and joins `patients`, `admissions`, `diagnoses_icd`, `labevents`, `d_labitems`, and optional `icustays` (`.csv` or `.csv.gz`).
2. **Lab Dictionary Builder (`build_labitem_dictionary`):** Maps `itemid -> {label, fluid, category, unit}` from `d_labitems` paired with empirical mode units (`valueuom`) from `labevents` to ground `configs/canonical_schema.yaml` lab definitions.
3. **ICD-10 Multimorbidity Trajectory (`get_patient_icd10_trajectory`):** Extracts sequence-ordered ICD-10 diagnosis codes (`icd_version == 10`) for Aiosa (2023) style multimorbidity inspection.
4. **ED Triage Linkage & FHIR R4 Realism (`link_ed_triage`, `export_patient_fhir_r4_bundle`):** Joins ED stays via `subject_id` (checking overlap with the `2,069` unique IDs inside `triage.csv`) and generates a schema-valid FHIR R4 `Bundle` containing `Patient`, `Condition` (`icd-10-cm`), and `Observation` (`itemid`, `valueQuantity`) resources stamped `NOT-A-MEDICAL-DEVICE`.
