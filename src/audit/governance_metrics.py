"""
Governance & Requirements Proxy Metrics Module (L7, L8, L9).
Literature trace:
  - Nazar 2026 (L7): Project-defined Explainability Rate (ER) & Security Rate (SR) proxies.
  - Schwarz 2025 (L8): AI Care Label & self-audit checklist.
  - Alghamdi 2025 (L9): FIXAIH six-guideline governance checklist.
"""

import os
import tempfile
from src.audit.hash_chain import AuditChain
from src.audit.privacy_aspect import redact_pii_dict, scan_for_pii_leakage
from src.data.missingness import check_data_compliance


def compute_er_sr_proxies(
    summary_results: dict,
    surrogate_verifications: dict,
    crosscheck_results: dict,
    evidence_cards_count: int,
) -> dict:
    """
    Computes project-defined proxy metrics for Nazar 2026:
      - ER (Explainability Rate Proxy): Mean surrogate rule fidelity + coverage of
        TreeSHAP + LIME/EBM cross-check + verified surrogate rules + evidence pointers across tasks.
      - SR (Security / Privacy Rate Proxy): Composite check of PII redaction rate (aspect test),
        SHA-256 hash-chain tamper detection pass rate, and compliance-gate block accuracy.
    All values reflect executed assertions, never fabricated baselines.
    """
    task_ids = list(summary_results.keys())
    n_tasks = max(len(task_ids), 1)

    # 1. Explainability Rate (ER) Components
    shap_present = sum(1 for tid in task_ids if len(summary_results[tid].get("shap_global_importances", {})) > 0)
    surr_verified = sum(1 for tid in task_ids if surrogate_verifications.get(tid, {}).get("formal_verification_status") == "VERIFIED")
    cross_present = sum(1 for tid in task_ids if tid in crosscheck_results)
    fidelities = [
        float(surrogate_verifications.get(tid, {}).get("teacher_fidelity_accuracy", 0.0))
        for tid in task_ids
    ]
    mean_fidelity = sum(fidelities) / n_tasks if fidelities else 0.0
    evidence_ready = 1.0 if evidence_cards_count > 0 else 0.0

    er_component_coverage = (
        (shap_present / n_tasks)
        + (surr_verified / n_tasks)
        + (cross_present / n_tasks)
        + evidence_ready
    ) / 4.0

    # Composite ER proxy weighting operational artifact coverage (50%) & rule fidelity (50%)
    er_proxy = 0.5 * er_component_coverage + 0.5 * mean_fidelity

    # 2. Security / Privacy Rate (SR) Components via live aspect & hash-chain probes
    probe_pii_payload = {
        "name": "SYNTHETIC_TEST",
        "cnic": "35202-0000000-1",
        "phone": "0300-0000000",
        "age": 55,
        "sys": 140,
        "creatinine": 1.4,
    }
    redacted = redact_pii_dict(probe_pii_payload)
    pii_scan = scan_for_pii_leakage(redacted)
    pii_check = 1.0 if (pii_scan["pii_free"] and "age" in redacted) else 0.0

    # Live SHA-256 chain verification & tamper detection test
    hash_check = 0.0
    with tempfile.TemporaryDirectory() as tmp:
        test_log = os.path.join(tmp, "sr_probe.jsonl")
        chain = AuditChain(test_log)
        chain.log_inference("probe", probe_pii_payload, 0.5, "Moderate", ["creatinine"])
        ok_res = chain.verify_integrity()
        # Inject tampering
        with open(test_log, "r", encoding="utf-8") as f:
            raw = f.read()
        with open(test_log, "w", encoding="utf-8") as f:
            f.write(raw.replace("0.5", "0.9"))
        tamper_res = chain.verify_integrity()
        if ok_res["valid"] and not tamper_res["valid"]:
            hash_check = 1.0

    # Live Compliance Gate checks
    bad_missing = check_data_compliance({"age": 55})
    bad_range = check_data_compliance({"age": 999, "sys": 500, "dia": 80, "hr": 80, "spo2": 98, "creatinine": 1.0, "hba1c": 6.0, "fbg": 100, "lvef": 55})
    good_record = check_data_compliance({"age": 55, "sys": 130, "dia": 80, "hr": 80, "spo2": 98, "creatinine": 1.0, "hba1c": 6.0, "fbg": 100, "lvef": 55})
    gate_check = (int(not bad_missing["compliant"]) + int(not bad_range["compliant"]) + int(good_record["compliant"])) / 3.0

    sr_proxy = (pii_check + hash_check + gate_check) / 3.0

    return {
        "definition_note": (
            "Project-defined ER/SR proxy scores inspired by Nazar 2026 (L7). "
            "Measured empirically from artifact coverage, surrogate rule fidelity, "
            "privacy redaction scans, hash-chain tamper verification, and compliance-gate checks."
        ),
        "explainability_rate_proxy": round(float(er_proxy), 4),
        "er_breakdown": {
            "treeshap_coverage": round(shap_present / n_tasks, 4),
            "surrogate_verification_coverage": round(surr_verified / n_tasks, 4),
            "lime_ebm_crosscheck_coverage": round(cross_present / n_tasks, 4),
            "offline_evidence_retriever_ready": evidence_ready,
            "mean_surrogate_rule_fidelity": round(float(mean_fidelity), 4),
        },
        "security_rate_proxy": round(float(sr_proxy), 4),
        "sr_breakdown": {
            "aspect_pii_redaction_pass": pii_check,
            "sha256_tamper_detection_pass": hash_check,
            "data_compliance_gate_pass_rate": round(float(gate_check), 4),
        },
    }
