# Interpretable-CDSS v2.4-CLINICAL UI Architecture

This directory contains the organized, production-grade Clinical Decision Support System (CDSS) user interface engineered for primary care and Basic Health Units (BHUs) across Pakistan and South Asia.

---

## Directory Structure

```
cdss/
├── index.html                           # Root launcher (redirects to ui/index.html)
└── ui/
    ├── index.html                       # Flagship Unified CDSS Single-Page Application (SPA)
    ├── screens/                         # Standalone screen pages with interconnected navigation
    │   ├── patient_directory.html       # Screen 1: Patient Registry & Queue Management
    │   ├── patient_intake.html          # Screen 2 (Step 1): Patient Context & Diagnostic Intake
    │   ├── primary_risk_summary.html    # Screen 3 (Step 2): Interpretable Primary Risk & SHAP
    │   └── all_diseases_overview.html   # Screen 4 (Step 3): All Diseases Comparative Risk Horizon
    ├── css/
    │   └── styles.css                   # Custom clinical styling, 45° hatch patterns, A4 print media
    ├── js/
    │   ├── app.js                       # State store, live CDSS inference engine, BMI/eGFR math, Urdu/EN
    │   └── fhir-export.js               # HL7 FHIR R4 Bundle exporter (Patient & RiskAssessment)
    └── assets/
        ├── DESIGN.md                    # Design tokens and clinical UI specification
        ├── screen_patient_directory.png # Visual design reference for Screen 1
        ├── screen_patient_intake.png    # Visual design reference for Screen 2
        ├── screen_primary_risk_summary.png # Visual design reference for Screen 3
        └── screen_all_diseases_overview.png # Visual design reference for Screen 4
```

---

## Core Capabilities & Clinical Modules

1. **Patient Registry & Identification Management (`screens/patient_directory.html` or `#directory`)**
   - Active OPD Live Queue with real-time search (by Name, CNIC, or Patient ID).
   - Filter pills: All Active, Recent Visits Today, Cardiac & Metabolic Cohort, Awaiting Intake.
   - Fast-track patient registration drawer with NADRA CNIC 13-digit masking (`35202-1234567-1`), automatic date-of-birth estimation, and biological sex toggle with live doodle avatars.

2. **Step 1: Patient Context & Diagnostic Intake (`screens/patient_intake.html` or `#intake`)**
   - Pre-loaded presets: Tariq Mahmood (Cardiac/Metabolic), Ayesha Bibi (Diabetic/Renal), M. Irfan (Ischemic).
   - Live physiological parameter calculators: real-time BMI with nutritional risk categorization.
   - Clinical symptom checklist: Exertional Dyspnea, Ankle Edema, Fatigue, Polyuria, Chest Tightness.
   - Laboratory biomarkers: Serum Creatinine with CKD-EPI eGFR calculation, LVEF Echo %, Fasting Glucose, HbA1c, uACR, Electrolytes, Platelets.
   - Clinical Decision Readiness meter checking data completeness before model inference.

3. **Step 2: Interpretable Primary Risk Summary (`screens/primary_risk_summary.html` or `#risk_summary`)**
   - Identifies highest probable pathology (e.g. Type 2 Diabetes Progression at 68% or Heart Failure at 65%).
   - Continuous risk calibration strata meter (0-100%) with 95% Confidence Intervals.
   - Co-primary acute risk strip (e.g. Heart Failure In-Hospital Decompensation).
   - Natural frequency visualization: interactive 10x10 (100-glyph) waffle dot array (68 red vs 32 gray).
   - CDSS explainability breakdown: Hyperglycemia, Early Nephropathy, Cardio-vascular interaction.
   - Doctor-Patient shared decision support with instant English / Urdu verbatim scripts and Web Speech API audio synthesis simulation.
   - Guideline-Directed Medical Therapy (GDMT) recommended clinical actions (ADA / PCS 2024).

4. **Step 3: All Diseases Comparative Risk Overview (`screens/all_diseases_overview.html` or `#all_diseases`)**
   - Cross-disease horizon visualizer (T2D, Heart Failure, 10-Yr ASCVD, CKD Stage 3+, Acute ED deterioration).
   - Interactive sorting: by Probability (High → Low) or by Severity / Clinical Acuity.
   - Filtering by organ system: Metabolic/Endocrine, Cardiovascular, Renal, Systemic.
   - Multimorbidity Synergistic Interaction nodes (Cardio-Renal axis, Reduced EF backpressure, Polypharmacy mitigation).
   - Compliant HL7 FHIR R4 JSON export and A4 printable clinical report generation.

5. **Additional Integrated Clinical Sections**
   - **Clinical Guidelines Browser (`#guidelines`)**: Searchable protocols for PCS 2024, ADA/PNDS 2024, KDIGO 2024, and WHO PEN.
   - **Dedicated Patient Counselling Desk (`#counselling`)**: Full-page dialogue script with bilingual voice playback and take-home lifestyle instruction printout.
   - **Audit Trail & Local BHU Sync (`#audit`)**: Immutable log of triage runs, inputs, and offline cache buffer.

---

## How to Run

You can view the UI directly in any web browser without needing any build tools or dependencies:

### Method 1: Direct File Opening
Double-click `ui/index.html` (or `index.html` in the root) to open it in Chrome, Edge, Firefox, or Safari.

### Method 2: Local Web Server
Run with Python:
```bash
python -m http.server 8000
```
Then navigate to `http://localhost:8000/ui/`.

Or with Node.js:
```bash
npx serve .
```

