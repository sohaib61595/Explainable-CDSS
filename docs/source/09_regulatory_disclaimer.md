# Regulatory & Clinical Safety Disclaimer (§9)

**Standard:** Section §9 Regulatory Governance Protocol  
**Document Version:** 2.4.0  
**Effective Date:** 2026-11-22  

---

> [!CAUTION]
> ### MANDATORY DISCLAIMER (§9 — VERBATIM)
> Research prototype for educational and decision-support research purposes. Not a medical device. Not validated for clinical use. It does not diagnose, treat, or replace clinical judgement. Predictions come from models trained on small, non-Pakistani-primary-care datasets (see each module's training population) and may be inaccurate for your patient. Explanations show how the model reached a score, not why the patient is ill.
>
> **THIS SOFTWARE IS AN ACADEMIC AND CLINICAL INFORMATICS RESEARCH PROTOTYPE. IT IS NOT A CERTIFIED MEDICAL DEVICE.**
>
> It has **NOT** received clearance, approval, or CE-mark certification from:
> - The United States Food and Drug Administration (US FDA) under 21 CFR Part 820 / 860 (SaMD).
> - The European Medicines Agency (EMA) under EU Medical Device Regulation (EU MDR 2017/745).
> - The Drug Regulatory Authority of Pakistan (DRAP) under the Medical Devices Rules 2017.

---

## 1. Intended Purpose & Boundary of Use

1. **Informational & Educational Demonstration Only:**
   This tool is engineered exclusively to demonstrate interpretable machine learning methodology (repeated cross-validation, Shapley additive explanations, isotonic calibration, and natural frequency communication) on small tabular clinical datasets.
2. **No Autonomous Decision-Making:**
   Under no circumstances should this software be utilized as the sole or primary basis for:
   - Initiating, modifying, or terminating pharmacological therapy.
   - Ordering invasive diagnostic procedures or surgeries.
   - Determining hospital admission, discharge, or emergency triage routing.
3. **Clinical Sovereignty:**
   The treating clinician retains complete and exclusive legal, ethical, and clinical responsibility for patient evaluation, diagnosis, prescription, and longitudinal management.

---

## 2. Model Estimations vs Clinical Truth

- **Risk Probabilities are Statistical Estimations:**
  A calibrated risk estimate (e.g. "68% probability of disease progression") indicates the statistical frequency observed in retrospective cross-validation cohorts. It does not predict with certainty whether an individual patient will experience an endpoint.
- **Biomarker Incompleteness:**
  Real-world pathophysiology involves confounding variables not captured in the 11 to 24 tabular features included in these datasets (e.g., patient adherence, genomics, socioeconomic factors, unmeasured laboratory trends).
- **False Positives and False Negatives:**
  As documented in `02_model_card.md`, all models produce both false positive and false negative classifications (e.g., Heart Failure sensitivity is 56.25% [95% CI: 46.67% – 65.81%]). Clinical judgment must always take precedence over software predictions.

---

## 3. UI Display Requirements (§9 Compliance Checklist)

To ensure clinical safety during demonstration and prototype testing, all graphical interfaces must adhere to the following rules:

- [x] **Top Disclaimer Banner:** A high-visibility banner (`NOT A MEDICAL DEVICE — CLINICAL DECISION SUPPORT ASSISTANT`) is permanently anchored at the top of every screen.
- [x] **Confidence Intervals:** Single-point probabilities must not be shown in isolation; 95% bootstrap confidence intervals must accompany all continuous risk estimates.
- [x] **Natural Frequency Visualization:** A 10×10 waffle grid (100-glyph array) must be accessible to convey natural frequencies (e.g., "68 out of 100 individuals") to prevent patient misinterpretation of percentages.
- [x] **SHAP Explainability:** All model scores must provide transparent feature attribution (top risk drivers and protective factors) to prevent "black box" reliance.
- [x] **No Direct Prescriptions:** Therapy suggestions are strictly labeled as general guideline summaries (e.g. ADA 2024 / PCS 2024) and must explicitly prompt the doctor to verify contraindications.

---

## 4. Regulatory Alignment Note (Non-Legal-Advice Summary)

> The summary below describes public statutory frameworks strictly for academic informatics framing and **does not constitute legal advice**. Items not directly verified in official local circulars are tagged **`TODO-VERIFY`**.

| Jurisdiction & Authority | Framework & Statutory Notion | Technical Alignment & Boundary of This Prototype |
| :--- | :--- | :--- |
| **European Union** (`EU AI Act` & `MDR`) | **Regulation (EU) 2024/1689 (EU AI Act)** interacts with **Regulation (EU) 2017/745 (MDR)**. AI components inside Class IIa+ medical devices requiring third-party Notified Body assessment qualify as **high-risk AI** under **Article 6(1) / Annex I** (imposing risk management Art. 9, data governance Art. 10, technical docs Art. 11, logging Art. 12, transparency Art. 13, human oversight Art. 14, accuracy/robustness Art. 15); standalone high-risk use-cases appear under Annex III. | Prototype implements Art. 10–15 technical patterns (data governance, SHA-256 append-only logging, TreeSHAP transparency, clinician kill-switch oversight, OOD/noise audits) in research mode only — **not CE-marked** and has undergone no Notified Body assessment. |
| **United States** (`US FDA CDS`) | **21st Century Cures Act §3060(a) / FD&C Act §520(o)(1)(E)** and FDA Final Guidance (*Clinical Decision Support Software*, Sept 2022) exclude software from medical-device oversight only if **all four criteria** hold: (1) does not acquire/process medical images or diagnostic signals, (2) displays/analyzes medical information & guidelines, (3) intended exclusively for a **Healthcare Professional (HCP)**, and (4) enables the HCP to **independently review the basis** for recommendations (failing any single criterion triggers **SaMD** oversight). | Exposes feature values, TreeSHAP attributions, CART rules, and non-prescriptive evidence cards for independent clinician verification; however, because a **Patient View** exists (`filter_payload_by_role`) and risk predictions rely on multivariate GBDT scores in research contexts, **clinical deployment would require formal FDA Pre-Submission/classification determination (`TODO-VERIFY`)** rather than assuming Non-Device exemption. |
| **Pakistan** (`DRAP`) | Under the **DRAP Act 2012** and **Medical Devices Rules 2017**, software and algorithms intended by their developer for medical diagnosis, prevention, monitoring, or clinical decision purposes fall under medical device definitions regulated by DRAP's Medical Devices Board (**MDB**) alongside establishment licensing/registration workflows. | Operated strictly offline as an unapproved **academic informatics research prototype** with local clinician control; DRAP-specific AI/ML continuous-learning & SaMD technical review checklists for primary-care AI deployment remain **`TODO-VERIFY`** pending national digital-health regulatory guidance. |
