# Requirements Engineering, Governance, Fault Tree & FIXAIH Audit (`L7`, `L8`, `L9`, `L10`)

---

## 1. GORE Goal Model & Clinical Use Cases (`L7`: Nazar 2026)

```mermaid
flowchart TD
    G0["Root Goal: Trustworthy Primary Care CDSS on CPU-Only Hardware"]
    G1["Softgoal: Clinical Interpretability & Transparency"]
    G2["Softgoal: Zero Data Leakage & Honest Uncertainty"]
    G3["Softgoal: Privacy-by-Design & Safety Fail-Safe"]
    G0 --> G1
    G0 --> G2
    G0 --> G3
    G1 --> T1["Exact TreeSHAP Waterfall + Global Beeswarm (L2, L11)"]
    G1 --> T2["LIME + EBM Cross-Checks (L2)"]
    G1 --> T3["Verified Depth-3 Surrogate Rule Path (L6)"]
    G1 --> T4["Offline Cited Evidence Cards (L5)"]
    G1 --> T5["Role-Specific Views: Clinician / CHW / Patient (L7)"]
    G2 --> T6["Train-Fold-Only Pipeline + MissingIndicators (L3, L4)"]
    G2 --> T7["5x3 CV + 1,000 Bootstrap CIs + ECE/DCA (L4)"]
    G3 --> T8["Aspect-Oriented PII Redaction + SHA-256 Chain (L7, P9)"]
    G3 --> T9["Data-Compliance Gate + Manual/Auto Kill-Switch (L3, L8)"]
```

### Primary Actors & Role-Specific Views (`src/audit/privacy_aspect.py`)
1. **Clinician (`viewerRole="clinician"`):** Full TreeSHAP waterfall trajectory, global Beeswarm, verified clinical-unit surrogate rule, reference ICD-10 codes, 95% intervals, and offline cited guideline cards.
2. **Community Health Worker / Triage Nurse (`viewerRole="nurse_chw"`):** Data-Compliance Gate status, top 3 abnormal vital/symptom triggers, verified rule path, and non-prescriptive medical officer escalation prompt.
3. **Patient (`viewerRole="patient"`):** 10×10 natural frequency dot array (`X out of 100`) + bilingual plain-language EN/Urdu overview with zero technical jargon.

---

## 2. Fault Tree Analysis (FTA) & Hazard Mitigation (`L7`, `L8`)

| Top Hazard Event | Underlying Fault Paths | Engineered Barrier / Code Verification |
| :--- | :--- | :--- |
| **H1: Silent Accuracy Collapse on Incomplete Input** | `>50% missingness` OR `out-of-range vital sign sensor glitch` | Pre-inference `check_data_compliance()` triggers `KillSwitchController` -> suppresses ML scores (`SAFE_FALLBACK_ACTIVE`). |
| **H2: Clinician Acts on Unexplained Black-Box Score** | Classifier lacks attribution OR explainer unstable | `TreeExplainer` + `LIME`/`EBM` audit + `distill_and_verify_surrogate()` guarantee rule completeness (`1.0`), 0 rule conflicts. |
| **H3: Patient PII Leak into Audit Logs** | Raw logs record Name, CNIC, Phone, or Subject IDs | Cross-cutting `redact_pii_dict` aspect strips all 14 PII keys prior to SHA-256 hashing in `src/audit/hash_chain.py`. |
| **H4: Post-Hoc Tampering with Decision Logs** | Local log line altered after consultation | `AuditChain.verify_integrity()` detects any `previous_hash` or SHA-256 digest mismatch (`tests/test_audit.py`). |
| **H5: Unauthorized Autonomous Treatment** | UI outputs medication dosages / orders | §9 safety banner across every screen; `configs/evidence_cards.json` vetted for zero prescriptive dosing text. |

---

## 3. Empirical Explainability Rate (`ER`) & Security Rate (`SR`) Proxies (`L7`)

Computed directly by executing `src/audit/governance_metrics.py` (`reports/metrics/governance_proxies.json`):
- **Explainability Rate (`ER`) Proxy:** **`0.9659`** (`96.59%`)
  - TreeSHAP coverage: `1.0` (4/4 models)
  - Verified surrogate rule coverage: `1.0` (4/4 models)
  - LIME + EBM cross-check coverage: `1.0` (4/4 models)
  - Offline evidence retriever ready: `1.0` (`configs/evidence_cards.json`)
  - Mean out-of-sample surrogate rule fidelity across tasks: **`0.9318`** (`(0.9625 + 0.9615 + 0.9833 + 0.8198) / 4`)
- **Security / Privacy Rate (`SR`) Proxy:** **`1.0000`** (`100.0%`)
  - Aspect PII redaction probe passed: `1.0` (`scan_for_pii_leakage` verified 0 PII keys exposed)
  - SHA-256 hash-chain tamper detection probe passed: `1.0`
  - Data-Compliance Gate pass rate across valid/incomplete/out-of-range probes: `1.0` (3/3)

---

## 4. FIXAIH Six-Guideline Compliance Checklist (`L9`: Alghamdi 2025)

1. **Data Quality:** Verified via automated profiling (`dataset_profiles.json`), missingness audit (`missingness_audit.json`), L3 25% missingness filter + MissingIndicators, and runtime Data-Compliance Gate.
2. **Transparency:** Verified via complete reporting of 15-fold CV metrics, negative findings (e.g., HF sensitivity limitations & Triage MLP vs depth-4 tree gap), and open-questions register (`10_open_questions.md`).
3. **Interpretability-by-Design:** Verified via exact TreeSHAP, LIME/EBM cross-checks, clinical-unit formally verified shallow surrogates, and linked offline evidence cards.
4. **Stakeholder Education:** Embedded directly inside React UI (`AboutModel.jsx`, `PrimaryRiskSummary.jsx` 10×10 natural frequency grid, bilingual EN/Urdu voice scripts).
5. **Regulatory Compliance:** Enforced §9 Research Prototype banner, zero prescribing, kill-switch fallback, and `.gitignore` exclusion of raw data.
6. **Continuous Real-World Evaluation:** Noise/MCAR stress audits executed (`stress_test_results.json`, `noise_robustness.json`); prospective rural BHU clinical validation logged cleanly as `TODO-VERIFY`.

---

## 5. Out-of-Scope Boundary: Federated & Differential Privacy Learning (`L10`: Qazi 2026)

In strict adherence to **L10**, multi-institutional Federated Learning (FL) and Differential Privacy (DP-SGD) are **excluded from implementation** in this prototype. Realizing FL/DP safely requires multi-center data sharing agreements, central aggregation orchestration, and GPU clusters—violating the project's single-node, offline CPU-only primary-care clinic architecture. It is documented strictly as Future Work.
