# Chapter 11: Open Questions & `TODO-VERIFY` Tracker (`docs/source/11_open_questions.md`, §7.3)

Cross-referenced with detailed engineering notes in `docs/source/10_open_questions.md`. Every unverified item is tracked transparently with explicit owner and status per Operating Rule #1 (Zero Fabrication).

| ID | Item / Question | Category | Owner | Status |
| :--- | :--- | :--- | :--- | :---: |
| **OQ-001** | Full bibliographic metadata & DOIs for Chapter 2 studies (`Chadaga 2024`, `Aiosa 2023`, `Gencer 2026`, `Schwarz 2025`, `Ortigossa 2024`, `Li 2025`, `Nazar 2026`, `Khan 2024`, `Alghamdi 2025`, `Qazi 2026`) | Literature | Student / Report Author | `TODO-VERIFY` |
| **OQ-002** | Full-text Pakistan PCS, PES, and MoNHSR&C guideline stubs (`pakistan_moh_stubs.yaml`) | Evidence KB | Supervisor / Clinician | `TODO-VERIFY` |
| **OQ-003** | Clinician sign-off on `reports/tables/p8_spot_check_table.csv` | Evidence KB | Clinical Supervisor | `PENDING` |
| **OQ-004** | External validation on local Pakistani BHU / `HAAZIQ` prospective cohorts | Clinical Validation | Research Team + IRB | `OPEN` |
| **OQ-005** | Missing `edstays.csv` (`ED-A` admission target) & exact synthetic ED expansion script (`222 → 4,000`) | Dataset Provenance | Dataset Owner | `OPEN` |
| **OQ-006** | Missing 100-patient `mimic_demo` relational CSVs in `data/raw/mimic_demo/` | Dataset Provenance | User / Dataset Setup | `OPEN` |
| **OQ-007** | Canonical NLM LOINC / SNOMED CT codes in `configs/canonical_schema.yaml` (`null`) | Interoperability | Student / Informaticist | `TODO-VERIFY` |
| **OQ-008** | Apollo CKD `bu` blood-urea vs. BUN assay unit confirmation | Clinical Formula | Clinical Reviewer | `TODO-VERIFY` |
| **OQ-009** | WHO haemoglobin adjustments for pregnancy / Northern Pakistan altitude | Clinical Formula | Clinical Reviewer | `TODO-VERIFY` |
| **OQ-010** | Verbatim Schwarz (2025) 30-item audit questionnaire & exact Nazar (2026) ER/SR formula constants | Governance | Literature Author | `TODO-VERIFY` |
| **OQ-011** | Official HL7 FHIR R4 JSON Schema bundle validation (`data/external/`) | Interoperability | Engineering / CI | `TODO-VERIFY` |
| **OQ-012** | Native-speaker Urdu clinical wording & RTL UX review (`src/cdss/app/i18n/ur.yaml`) | Localization | Bilingual Physician/CHW | `PENDING` |
| **OQ-013** | Execute `docker build` & `docker run` on a Docker-enabled host (`docker` CLI absent on Windows build host) | Packaging | DevOps / CI Runner | `TODO-VERIFY` |
| **OQ-014** | Pakistan DRAP AI/ML-specific SaMD continuous-learning sub-guidance | Regulatory | Regulatory Reviewer | `TODO-VERIFY` |
| **OQ-015** | Bootstrap 95% CIs for AUPRC, Brier, and ECE inside P5 `*_run.json` files (currently `null` in §7.5 export) | Experiment Records | Engineering | `OPEN` |
