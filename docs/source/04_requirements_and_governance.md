# Requirements Engineering, Governance, Fault Tree & FIXAIH Audit (`L7`, `L8`, `L9`, `L10`, `P8`–`P9`)

---

## 1. GORE Goal Model, Role Use-Cases & Traceable Requirements (`L7`: Nazar 2026; `P9`)

```mermaid
flowchart TD
    G0["Root Goal: Trustworthy Offline Primary-Care CDSS on CPU-Only Hardware"]
    G1["G-TRUST: Exact TreeSHAP, Clinical-Unit Rules & Bilingual Narratives"]
    G2["G-CONSISTENCY: Rule Completeness, 0 Conflicts & Honest Concordance"]
    G3["G-EVIDENCE: Paraphrased Offline YAML Cards & Pending Clinician Review"]
    G4["G-SAFETY: Compliance Gate, OOD Guard, Model SHA-256 & Kill-Switch"]
    G5["G-PRIVACY: Aspect PII Stripping, Role Filters & Canonical Hash-Chained JSONL"]
    G0 --> G1
    G0 --> G2
    G0 --> G3
    G0 --> G4
    G0 --> G5
    G1 --> R1["R-001..R-004: Additivity <=1e-6, |rho|>0.80 warnings, EN/UR YAML, p95<=50ms"]
    G2 --> R2["R-005..R-006: Depth<=4 CART verified, REVIEW_NEEDED preserved"]
    G3 --> R3["R-007..R-008: <=40-word cards, BM25+TF-IDF top-8 driver retrieval"]
    G4 --> R4["R-009..R-012: Compliance gate, Mahalanobis+IF OOD, SHA-256 check, Feature flags"]
    G5 --> R5["R-013..R-016: PII redaction aspect, Patient privacy view, SHA256(prev||json) verify_chain()"]
```

### Primary Actors & Role Use-Cases (`src/cdss/governance/roles.py`)
1. **Clinician (`role="clinician"`):** Inspects calibrated risk probability & 95% bounds, top-k TreeSHAP clinical-unit drivers & `|rho| > 0.80` cautions, `depth <= 4` CART rule path, `REVIEW_NEEDED` directionality flags, bilingual EN/Urdu narratives, offline guideline cards (`"pending clinician review"`), and records non-destructive clinical override/feedback.
2. **Patient (`role="patient"`):** Views plain-language EN/Urdu risk band summary and `X out of 100` natural-frequency framing with technical SHAP logits, biomarker values, and surrogate internals strictly hidden (`show_technical_shap: false`, `show_numeric_biomarkers: false`).
3. **Developer / Auditor (`role="developer_auditor"`):** Audits `v2.5.1` config/data/model SHA-256 hashes, exact TreeSHAP additivity error (`<= 1e-6`), surrogate leaf coverage, OOD diagnostics, and `CanonicalAuditLedger.verify_chain()`.

### Traceability Matrix (`R-001`–`R-016`, `src/cdss/governance/requirements.py`)
| Req ID | Goal | Requirement Specification | Code Module | Automated Test Coverage |
| :--- | :---: | :--- | :--- | :--- |
| `R-001` | `G-TRUST` | TreeSHAP `tree_path_dependent` additivity max abs error `<= 1e-6`. | `cdss/explain/shap_engine.py` | `test_p7_treeshap_dual_additivity_and_correlation_clusters` |
| `R-002` | `G-TRUST` | Emit Ortigossa (2024) cluster warnings when `\|rho\| > 0.80`. | `cdss/explain/shap_engine.py` | `test_p7_treeshap_dual_additivity_and_correlation_clusters` |
| `R-003` | `G-TRUST` | Deterministic EN/UR YAML template narratives (`@lru_cache`). | `cdss/explain/narrative.py` | `test_p7_stability_sparsity_bilingual_narratives_and_roles` |
| `R-004` | `G-TRUST` | 1,000-patient single-instance Prediction+SHAP+Narrative `p95 <= 50 ms`. | `cdss/eval/latency.py` | `test_p7_single_patient_latency_benchmark_structure` |
| `R-005` | `G-CONSISTENCY` | Depth-`<= 4` CART rule completeness `1.0`, `0` conflicts, AUROC/coverage. | `cdss/explain/surrogate_rules.py` | `test_p7_surrogate_depth_cap_completeness_consistency_and_faithfulness` |
| `R-006` | `G-CONSISTENCY` | Preserve clinical-expectation inversions (`REVIEW_NEEDED`) without hiding. | `cdss/explain/sanity.py` | `test_p7_clinical_expectation_concordance_preserves_disagreements` |
| `R-007` | `G-EVIDENCE` | Enforce `<= 40`-word paraphrased YAML cards + unopened `TODO-VERIFY` stubs. | `cdss/evidence/cards.py` | `test_p8_kb_yaml_schema_and_pending_review_flags` |
| `R-008` | `G-EVIDENCE` | Deterministic BM25+TF-IDF+exact-match retrieval with `"pending clinician review"`. | `cdss/evidence/retriever.py` | `test_p8_deterministic_retrieval_synonym_fallback_and_eval` |
| `R-009` | `G-SAFETY` | Input validation aspect decorator blocks `>50%` missing or out-of-range inputs. | `cdss/governance/requirements.py` | `test_p9_aspect_decorators_gate_redaction_role_and_audit` |
| `R-010` | `G-SAFETY` | Range + regularized Mahalanobis + `IsolationForest` OOD fallback guard. | `cdss/governance/killswitch.py` | `test_p9_killswitch_ood_hash_and_feature_flags` |
| `R-011` | `G-SAFETY` | SHA-256 model integrity check triggers `"model unavailable/insufficient data — use clinical judgement"`. | `cdss/governance/killswitch.py` | `test_p9_killswitch_ood_hash_and_feature_flags` |
| `R-012` | `G-SAFETY` | Config + runtime `disabled_modules` feature flag engages safe fallback. | `cdss/governance/killswitch.py` | `test_p9_killswitch_ood_hash_and_feature_flags` |
| `R-013` | `G-PRIVACY` | Cross-cutting `@enforce_pii_redaction` strips 14+ direct PII fields. | `cdss/governance/requirements.py` | `test_p9_aspect_decorators_gate_redaction_role_and_audit` |
| `R-014` | `G-PRIVACY` | `@enforce_role_explanation_filter` masks technical internals in `patient` view. | `cdss/governance/roles.py` | `test_p9_aspect_decorators_gate_redaction_role_and_audit` |
| `R-015` | `G-PRIVACY` | Append-only canonical JSONL ledger computing `SHA256(prev_hash \|\| canonical_json)`. | `cdss/governance/audit_log.py` | `test_p9_canonical_audit_ledger_and_tamper_detection` |
| `R-016` | `G-PRIVACY` | `verify_chain()` fails on any record edit, override tamper, or linkage break. | `cdss/governance/audit_log.py` | `test_p9_canonical_audit_ledger_and_tamper_detection` |

### Cross-Cutting Aspect-Oriented Middleware (`src/cdss/governance/requirements.py`)
1. `@enforce_input_validation_gate` — Pre-execution compliance check suppressing unsafe inference.
2. `@enforce_pii_redaction` — Strips direct identifiers before downstream execution or logging.
3. `@enforce_audit_logging(ledger)` — Appends timestamp, role, module, model hash, input hash, policy-controlled snapshot, prediction, band, top drivers & clinician feedback onto JSONL ledger.
4. `@enforce_role_explanation_filter` — Projects response strictly per actor authorization (`clinician`, `patient`, `developer_auditor`).

---

## 2. Fault Tree Analysis (FTA) & Hazard Mitigation (`L7`, `L8`, `P9` — `reports/figures/p9_fault_tree.png`)

```mermaid
flowchart TD
    TOP["TOP HAZARD (OR): Clinician Misled by Wrong or Unsafe CDSS Output"]
    B1["Input & Schema Faults"]
    B2["Model, Calibration & OOD Faults"]
    B3["Explanation & UI Faults"]
    B4["Privacy & Audit Faults"]
    TOP --> B1
    TOP --> B2
    TOP --> B3
    TOP --> B4
    B1 --> L1["FTA-L1: Missing-Data Error"]
    B1 --> L2["FTA-L2: Unit Mismatch (mg/dL vs umol/L, C vs F)"]
    B2 --> L3["FTA-L3: Prevalence Shift (Sylhet 61.5% -> BHU)"]
    B2 --> L4["FTA-L4: Stale or Corrupted Model"]
    B2 --> L5["FTA-L5: Out-of-Distribution Input"]
    B3 --> L6["FTA-L6: Explanation / Cluster Instability"]
    B3 --> L7["FTA-L7: UI Misreading or Unvetted Citations"]
    B4 --> L8["FTA-L8: PII Exposure or Audit Tamper"]
```

![Fault Tree Analysis Diagram](../../reports/figures/p9_fault_tree.png)

| Leaf ID | Hazard Description | Engineered Mitigation Barrier | Automated Verification Test |
| :--- | :--- | :--- | :--- |
| **`FTA-L1`** | Missing-data collapse (`>50%` nulls) | `check_data_compliance()` + `FoldMissingnessIndicator` + Kill-Switch fallback | `test_xai_and_governance.py::test_l3_data_compliance_gate` |
| **`FTA-L2`** | Unit error (`mg/dL` vs `umol/L`, °C vs °F) | `FeatureSpec` canonical bounds + `VitalPlausibility` (°C->°F) + CKD urea guard | `test_p0_p3_gates.py`; `test_p4_to_p6_gates.py` |
| **`FTA-L3`** | Prevalence shift (Sylhet hospital -> BHU) | Bayes log-odds prior-shift slider (`adjust_probability_prior_shift`) + disclosure | `test_adapters_and_audits.py::test_api_predict_honors_diabetes_prior_shift_slider` |
| **`FTA-L4`** | Stale / corrupted model binary | `GovernanceKillSwitch` SHA-256 hash verification + module feature flags | `test_p8_p9_governance.py::test_p9_killswitch_ood_hash_and_feature_flags` |
| **`FTA-L5`** | Out-of-distribution input vector | `TrainingDistributionGuard` (range + Mahalanobis + `IsolationForest`) fallback | `test_p8_p9_governance.py::test_p9_killswitch_ood_hash_and_feature_flags` |
| **`FTA-L6`** | Explanation instability / collinearity | Exact TreeSHAP (`<= 1e-6`) + `\|rho\| > 0.80` cluster warnings + bounded noise checks | `test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters` |
| **`FTA-L7`** | UI misreading or unreviewed guidelines | `patient` view hides numerics + `10x10` frequency + `"pending clinician review"` badge | `test_p7_explainability.py`; `test_p8_p9_governance.py` |
| **`FTA-L8`** | PII leak or post-hoc audit tampering | `@enforce_pii_redaction` + `CanonicalAuditLedger.verify_chain()` SHA-256 linkage | `test_p8_p9_governance.py::test_p9_canonical_audit_ledger_and_tamper_detection` |

---

## 3. Project-Defined Explainability Rate (`ER`) & Security Rate (`SR`) Proxies (`L7`, `P9`)

> **Disclaimer:** *Nazar (2026)* motivates Explainability Rate (ER) and Security Rate (SR) governance telemetry; because the full author equations could not be verified verbatim from the paper text, this repository defines and computes transparent project-level proxies from live executed outputs (`reports/metrics/p9_governance_audit.json`, `reports/metrics/governance_proxies.json`):

- **P9 `ER_project` (`compute_p9_er_sr_proxies`):** **`1.0000`** (`100.0%`) across all `12` Gate G5 cases & `4` cohorts:
  - `treeshap_additivity_rate`: `1.0000` (`path_dependent` `<= 1e-6` on all 4 cohorts)
  - `surrogate_verified_rate`: `1.0000` (`4/4` depth `<= 4` CART surrogates verified)
  - `role_appropriate_view_rate`: `1.0000` (`12/12` Gate G5 examples strip patient biomarker/SHAP internals)
  - `evidence_citation_badge_rate`: `1.0000` (`100%` of active citations display source + `"pending clinician review"`, `91.67%` top-driver concordance in `reports/metrics/p8_evidence_eval.json`)
- **P9 `SR_project` (`compute_p9_er_sr_proxies`):** **`1.0000`** (`100.0%` across `7/7` automated checks covering PII redaction `R-013`, role privacy `R-014`, canonical ledger append & tamper fail `R-015/R-016`, compliance gate `R-009`, SHA-256 hash mismatch `R-011`, and module feature flag fallback `R-012`).

---

## 4. Adapted Schwarz (2025) Self-Audit & FIXAIH Six-Guideline Matrix (`L8`, `L9`, `P9`)

> **Adaptation Notice:** *The 3-family checklist below (`src/cdss/governance/audit_checklist.py`) is an **ADAPTED SELF-ASSESSMENT** modeled on the Schwarz (2025) three-family criteria (`Conceptual Basics`, `Data & Algorithm Design`, `Assessment Metrics`). Obtaining the paper's verbatim 30-question item catalogue requires direct access from the authors/publisher (`TODO-VERIFY` in `10_open_questions.md`).*

- **Schwarz-Adapted Self-Audit Counts:** **`9` Addressed**, **`1` Partial** (`SC-CB-04`: verbatim 30-question survey `TODO-VERIFY`), **`1` Not addressed** (`SC-AM-04`: prospective Pakistani BHU clinical validation pending).
- **FIXAIH Six-Guideline Audit (`evaluate_fixaih_checklist`):**
  1. **Data Quality (`VERIFIED`):** `reports/metrics/missingness_audit.json`, `reports/tables/profile_*.csv`, `src/cdss/data/leakage_audit.py`.
  2. **Transparency (`VERIFIED`):** `reports/metrics/p5_model_selection.json`, `reports/metrics/p6_ablations.json`, `docs/source/02_model_card.md`, dynamic JSON-backed Model Cards (`reports/governance/model_cards_v2.5.1.md`).
  3. **Interpretability-by-Design (`VERIFIED`):** `reports/metrics/p7_explainability_summary.json`, `reports/metrics/p7_worked_examples.json`, `src/cdss/explain/`.
  4. **Stakeholder Education (`VERIFIED`):** `src/cdss/evidence/kb/*.yaml`, one-page AI Care Labels (`reports/governance/ai_care_labels_v2.5.1.md`), EN/Urdu narratives, `AboutModel.jsx`.
  5. **Regulatory Compliance (`VERIFIED`):** `docs/source/09_regulatory_disclaimer.md` (§9 + EU AI Act / FDA CDS / DRAP alignment), `killswitch.py`, `.gitignore` raw-data exclusion.
  6. **Continuous Real-World Evaluation (`PROSPECTIVE_PENDING`):** Offline noise/MCAR audits complete; prospective local BHU clinical validation logged cleanly as `TODO-VERIFY` (`10_open_questions.md`).

---

## 5. Out-of-Scope Boundary: Federated & Differential Privacy Learning (`L10`: Qazi 2026)

Per **L10**, multi-institutional Federated Learning (FL) and Differential Privacy (DP-SGD) remain **excluded from implementation** because cross-hospital orchestration servers and GPU clusters violate the single-clinic offline CPU-only primary-care deployment architecture. Documented strictly as Future Work.