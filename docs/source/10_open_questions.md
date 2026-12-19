# Open Questions & Items Marked `TODO-VERIFY`

Per Operating Rule #1 (**Never Fabricate**), any empirical claim, bibliographic detail, or clinical threshold that cannot be directly verified from executed workspace code artifacts or verified references is listed here as `TODO-VERIFY`.

---

## 1. Chapter 2 Literature Review Bibliographic Metadata (`docs/source/02_literature_basis.md`)

While the exact author-year keys and findings (`L1`–`L11`) were provided in the project specification (§1 Project Context), full bibliographic strings (full author lists, journal titles, volume/page numbers, DOIs) from Chapter 2 of the project report have not yet been supplied in the workspace repository:
- `Chadaga 2024`: TODO-VERIFY (full title, journal, DOI)
- `Aiosa 2023`: TODO-VERIFY (full title, journal, DOI)
- `Gencer 2026`: TODO-VERIFY (full title, journal, DOI)
- `Schwarz 2025`: TODO-VERIFY (full title, journal, DOI)
- `Ortigossa 2024`: TODO-VERIFY (full title, journal, DOI)
- `Li 2025`: TODO-VERIFY (full title, journal, DOI)
- `Nazar 2026`: TODO-VERIFY (full title, journal, DOI)
- `Khan 2024`: TODO-VERIFY (full title, journal, DOI)
- `Alghamdi 2025`: TODO-VERIFY (full title, journal, DOI)
- `Qazi 2026`: TODO-VERIFY (full title, journal, DOI)

---

## 2. Regional Pakistani Clinical Guidelines & Localization

- **Unopened Pakistan Guideline Stubs (`src/cdss/evidence/kb/pakistan_moh_stubs.yaml`):** Per P8 zero-fabrication policy, full-text local guidance documents that could not be opened directly in-session are stored as formal stubs (`verified_by: pending`, `claim_paraphrase: TODO-VERIFY`) rather than inferred:
  - **`EV-PK-PCS-STUB`:** Pakistan Cardiac Society (PCS) local HFrEF protocol (`https://pakheartjournal1.pcs.org.pk/` -> `TODO-VERIFY`; international fallback uses verified ESC 2021 Heart Failure Guidelines `DOI: 10.1093/eurheartj/ehab368`).
  - **`EV-PK-PES-STUB`:** Pakistan Endocrine Society (PES / PROMPT) Type 2 Diabetes consensus (`https://pakendosociety.org/` -> `TODO-VERIFY`; international fallback cites verified ADA 2024 `DOI: 10.2337/dc24-S002` & WHO PEN 2020 `ISBN: 978-92-4-000922-6`).
  - **`EV-PK-MOH-STUB`:** Ministry of National Health Services, Regulations & Coordination (MoNHSR&C) National NCD Primary Care Operational Protocol (`https://www.nhsrc.gov.pk/` -> `TODO-VERIFY`).
- **Pending Human Supervisor Review (`reports/tables/p8_spot_check_table.csv`):** All active P8 guideline cards enforce `"pending clinician review"` until a verified clinician reviews the exported spot-check table and signs the `clinician_review_supervisor` column.

---

## 3. Clinical Validation & Generalization Gaps

- **Prospective Pakistani Primary Care / BHU External Validation:** Models are evaluated via 15-fold Repeated Stratified Cross-Validation on four retrospective datasets (`chronic_kidney_disease.csv` UCI/India cohort, `early_stage_diabetes.csv` Sylhet/Bangladesh cohort, `pakistan_heart_failure.csv` Faisalabad/Ahmad et al. tertiary cohort, `triage.csv` MIMIC-IV US ED cohort). External prospective calibration in rural Pakistani Basic Health Units remains **TODO-VERIFY**.
- **Triage Acuity Demographic Fairness (`L8`):** Because `triage.csv` is a de-identified vitals-only export lacking biological sex and age columns, demographic subgroup bias metrics for `triage_acuity` are explicitly marked **NOT AVAILABLE / TODO-VERIFY** until linked with demographic intake logs.
- **Laboratory Biomarker Mapping in Primary Intake UI:** The primary intake UI captures 16 core outpatient parameters; specialized urinalysis fields (urine specific gravity `sg`, microscopic `rbc`, pus cells `pc`, creatinine phosphokinase `cpk`) use missingness imputation/default baselines when unmeasured at point of care. Point-of-care dipstick/lab integration is queued for Phase 2.

---

## 4. Missing Source Files & Pending Verifications (§3.4, §3.5, §3.6)

- **`edstays.csv` & Exact Synthetic ED Expansion Script (§3.4):** `datasets/triage.csv` (`data/raw/triage_acuity/triage.csv`) contains the `triage` table only (`4,000 × 11`); `edstays.csv` (providing `disposition`, `arrival_transport`, `intime`, `outtime`, `gender`, `race`) is missing, blocking **ED-A (`disposition == ADMITTED`)**. Additionally, the exact user script/notes explaining how rows `222..3999` were generated from the ~222 original MIMIC-IV-ED demo rows are requested from the user (`data_cards/ed_triage.md` under *Synthetic provenance*).
- **`mimic_demo` Relational CSVs (§3.5):** The 100-patient ODbL 1.0 relational tables (`patients.csv`, `admissions.csv`, `diagnoses_icd.csv`, `labevents.csv`, `d_labitems.csv`, `icustays.csv`) are not yet present in `data/raw/mimic_demo/`. Adapter logic (`src/adapters/mimic_demo_adapter.py`) is verified against schema-faithful fixtures pending real file placement.
- **Canonical Schema LOINC / SNOMED CT Codes (§3.6):** All terminology identifiers in `configs/canonical_schema.yaml` are currently set to `null` (`TODO-VERIFY`) rather than guessed, awaiting lookup against verified NLM LOINC / SNOMED CT distributions or MIMIC-IV `d_labitems`.

---

## 5. P4–P6 Clinical Formula & Subgroup Verification Gaps
- **Apollo CKD `bu` Blood Urea vs BUN Units (`TODO-VERIFY`):** In `chronic_kidney_disease.csv`, `bu` represents serum blood urea measurements without explicit assay unit metadata distinguishing whole blood urea (mg/dL, requiring `Urea / 2.1428` conversion to BUN) from direct BUN. Per `Operating Rule #1`, `ClinicalDerivedTransformer` omits `bun_creatinine_ratio` on `ckd` until verified against the source clinical protocol.
- **WHO Hemoglobin Threshold Modifiers (`TODO-VERIFY`):** Adult non-pregnant sea-level WHO (2011) thresholds (`< 13.0 g/dL` male, `< 12.0 g/dL` female) are enforced strictly when both `hemo` and `sex` exist; pregnancy-trimester (`< 11.0 g/dL`) and high-altitude Northern Pakistan haemoglobin adjustments are marked `TODO-VERIFY` and not automatically applied.
- **Underpowered Subgroup Fairness Cells (`P6`):** In `pakistan_heart_failure.csv`, patients aged `< 45` total `n = 18` with only `1` positive mortality event, flagged automatically as `INSUFFICIENT_EVIDENCE` (`reports/metrics/p6_subgroups.json`). Fair generalization conclusions require larger multi-center sampling.

---

## 6. Governance Catalogue & Formula Verifications (`P9` -> `TODO-VERIFY`)

- **Schwarz (2025) Original Verbatim 30-Question Audit Catalogue:** The workspace self-audit (`src/cdss/governance/audit_checklist.py`) implements an explicit **ADAPTED SELF-ASSESSMENT** across the three literature families (`Conceptual Basics`, `Data & Algorithm Design`, `Assessment Metrics`). Obtaining the authors' verbatim 30-item questionnaire from the primary publication remains **`TODO-VERIFY`**.
- **Nazar (2026) Author Formula Constants for ER / SR:** Exact mathematical weightings/constants from Nazar (2026) were not directly readable in workspace documents; `src/cdss/governance/requirements.py` (`compute_p9_er_sr_proxies`) clearly reports project-defined operational proxies (`ER_project`, `SR_project`) without claiming author equivalence (`TODO-VERIFY`).
- **Pakistan DRAP AI/ML-Specific SaMD Sub-Guidance:** Broad Medical Devices Rules 2017 definitions apply to medical software under DRAP MDB; dedicated Pakistani AI/ML continuous-learning review guidance remains **`TODO-VERIFY`**.

---

## 7. P11–P13 Packaging, Interoperability & Localization (`TODO-VERIFY`)

- **Official HL7 FHIR R4 JSON Schema Validation (`src/cdss/interop/fhir.py`):** Structural validation checks (`resourceType`, `status`, `probabilityDecimal in [0, 1]`, `qualitativeRisk`, contained `Observation` `basis` refs, SHAP/version/disclaimer extensions) pass offline; validation against the downloaded official HL7 FHIR R4 JSON Schema bundle (`data/external/`) remains **`TODO-VERIFY`** because default builds run offline.
- **Native-Speaker Urdu Clinical Terminology Review (`src/cdss/app/i18n/ur.yaml`):** EN/UR RTL Streamlit UI displays an explicit `pending native-speaker clinician review` notice. Clinical phrasing and low-literacy patient wording await sign-off from a bilingual Pakistani physician/CHW (`TODO-VERIFY`).
- **Build-Host External CLIs Absent (`reports/metrics/p12_hardware_profile.json`):** `docker`, `libreoffice` (`soffice`), and `pandoc` are not installed on the Windows build host. Therefore: (a) `Dockerfile` is authored and statically tested (`python:3.11-slim`, CPU-only, port `8501`/`8000`) but `docker build`/`docker run` was **not executed** on this host (`TODO-VERIFY` on a Docker-enabled runner); (b) `docs/CDSS_Project_Documentation.docx` is generated via `python-docx` and `docs/CDSS_Project_Documentation.pdf` is exported via Windows **MS Word COM** (`ExportAsFixedFormat`), not LibreOffice.
