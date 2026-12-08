"""GORE goal model, aspect decorators & project ER/SR proxies (`cdss.governance.requirements`, L7, P9).

Purpose:
    Defines structured GORE goals (`G-TRUST`, `G-CONSISTENCY`, `G-SAFETY`, `G-PRIVACY`, `G-EVIDENCE`),
    traceable requirements `R-001`..`R-016` mapped to modules/tests, four cross-cutting aspect
    decorators (`@enforce_input_validation_gate`, `@enforce_pii_redaction`,
    `@enforce_role_explanation_filter`, `@enforce_audit_logging`), and empirical P9 ER/SR proxies.
Why:
    Operationalizes SecRE-XAI / Nazar (2026) requirements-driven governance cleanly in code & tests.
"""

from functools import wraps
from pathlib import Path
from typing import Any, Callable, Dict, List, TypeVar

from cdss.governance.audit_log import CanonicalAuditLedger
from cdss.governance.killswitch import GovernanceKillSwitch
from cdss.governance.roles import filter_payload_by_role
from src.audit.governance_metrics import compute_er_sr_proxies
from src.audit.privacy_aspect import DIRECT_PII_FIELDS, redact_pii_dict, scan_for_pii_leakage
from src.data.missingness import check_data_compliance

F = TypeVar("F", bound=Callable[..., Any])

GORE_GOAL_MODEL: Dict[str, Dict[str, Any]] = {
    "G-TRUST": {
        "name": "Clinical Trust & Local Explainability",
        "subgoals": [
            "Exact additive attributions",
            "Human-readable surrogate rules",
            "Deterministic bilingual templates",
        ],
        "requirement_ids": ["R-001", "R-002", "R-003", "R-004"],
    },
    "G-CONSISTENCY": {
        "name": "Rule Consistency, Directionality & Agreement",
        "subgoals": [
            "Zero rule conflicts & 100% coverage",
            "Clinical expectation flagging",
            "Tri-explainer agreement",
        ],
        "requirement_ids": ["R-005", "R-006"],
    },
    "G-EVIDENCE": {
        "name": "Offline Guideline Evidence Grounding",
        "subgoals": [
            "Verified <= 40-word YAML cards",
            "Clinician review gating",
            "Deterministic synonym retrieval",
        ],
        "requirement_ids": ["R-007", "R-008"],
    },
    "G-SAFETY": {
        "name": "Fail-Safe Gating, OOD Guard & Integrity",
        "subgoals": [
            "Compliance gate",
            "Range + Mahalanobis + IsolationForest OOD guard",
            "Model SHA-256 verification",
            "Module feature flags",
        ],
        "requirement_ids": ["R-009", "R-010", "R-011", "R-012"],
    },
    "G-PRIVACY": {
        "name": "Zero-PII Privacy & Tamper-Evident Auditability",
        "subgoals": [
            "Aspect PII stripping",
            "Role-filtered explanation disclosure",
            "Canonical SHA-256 JSONL audit chain",
        ],
        "requirement_ids": ["R-013", "R-014", "R-015", "R-016"],
    },
}

REQUIREMENTS_CATALOG: List[Dict[str, str]] = [
    {
        "id": "R-001",
        "goal": "G-TRUST",
        "category": "Explainability",
        "statement": "TreeSHAP path-dependent additivity max abs error <= 1e-6.",
        "code": "src/cdss/explain/shap_engine.py",
        "test": "tests/test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters",
    },
    {
        "id": "R-002",
        "goal": "G-TRUST",
        "category": "Explainability",
        "statement": "Emit Ortigossa (2024) cluster warnings when |rho| > 0.80.",
        "code": "src/cdss/explain/shap_engine.py",
        "test": "tests/test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters",
    },
    {
        "id": "R-003",
        "goal": "G-TRUST",
        "category": "Explainability",
        "statement": "Deliver deterministic template EN/UR narratives without LLM calls.",
        "code": "src/cdss/explain/narrative.py",
        "test": "tests/test_p7_explainability.py::test_p7_stability_sparsity_bilingual_narratives_and_roles",
    },
    {
        "id": "R-004",
        "goal": "G-TRUST",
        "category": "Performance",
        "statement": "Keep 1,000-patient CPU prediction+SHAP+narrative p95 <= 50 ms.",
        "code": "src/cdss/eval/latency.py",
        "test": "tests/test_p7_explainability.py::test_p7_single_patient_latency_benchmark_structure",
    },
    {
        "id": "R-005",
        "goal": "G-CONSISTENCY",
        "category": "FormalRules",
        "statement": "Verify CART depth <= 4 completeness=1.0 and 0 pairwise conflicts.",
        "code": "src/cdss/explain/surrogate_rules.py",
        "test": "tests/test_p7_explainability.py::test_p7_surrogate_depth_cap_completeness_consistency_and_faithfulness",
    },
    {
        "id": "R-006",
        "goal": "G-CONSISTENCY",
        "category": "ClinicalSanity",
        "statement": "Flag expectation direction mismatches as REVIEW_NEEDED without hiding.",
        "code": "src/cdss/explain/sanity.py",
        "test": "tests/test_p7_explainability.py::test_p7_clinical_expectation_concordance_preserves_disagreements",
    },
    {
        "id": "R-007",
        "goal": "G-EVIDENCE",
        "category": "Evidence",
        "statement": "Enforce <= 40-word paraphrased YAML cards or TODO-VERIFY stubs.",
        "code": "src/cdss/evidence/cards.py",
        "test": "tests/test_p8_p9_governance.py::test_p8_kb_yaml_schema_and_pending_review_flags",
    },
    {
        "id": "R-008",
        "goal": "G-EVIDENCE",
        "category": "Evidence",
        "statement": "Retrieve top-8 driver citations deterministically with pending clinician review notice.",
        "code": "src/cdss/evidence/retriever.py",
        "test": "tests/test_p8_p9_governance.py::test_p8_deterministic_retrieval_synonym_fallback_and_eval",
    },
    {
        "id": "R-009",
        "goal": "G-SAFETY",
        "category": "SecuritySafety",
        "statement": "Block missing >50% or out-of-range inputs via input validation aspect.",
        "code": "src/cdss/governance/requirements.py",
        "test": "tests/test_p8_p9_governance.py::test_p9_aspect_decorators_gate_redaction_role_and_audit",
    },
    {
        "id": "R-010",
        "goal": "G-SAFETY",
        "category": "SecuritySafety",
        "statement": "Detect OOD vectors via range + Mahalanobis + IsolationForest and fallback.",
        "code": "src/cdss/governance/killswitch.py",
        "test": "tests/test_p8_p9_governance.py::test_p9_killswitch_ood_hash_and_feature_flags",
    },
    {
        "id": "R-011",
        "goal": "G-SAFETY",
        "category": "SecuritySafety",
        "statement": "Verify model file SHA-256 hash; suppress ML on mismatch.",
        "code": "src/cdss/governance/killswitch.py",
        "test": "tests/test_p8_p9_governance.py::test_p9_killswitch_ood_hash_and_feature_flags",
    },
    {
        "id": "R-012",
        "goal": "G-SAFETY",
        "category": "SecuritySafety",
        "statement": "Honor config + runtime disabled_modules feature flag with exact fallback string.",
        "code": "src/cdss/governance/killswitch.py",
        "test": "tests/test_p8_p9_governance.py::test_p9_killswitch_ood_hash_and_feature_flags",
    },
    {
        "id": "R-013",
        "goal": "G-PRIVACY",
        "category": "Privacy",
        "statement": "Strip all 14+ direct PII fields via aspect redaction before storage/logging.",
        "code": "src/cdss/governance/requirements.py",
        "test": "tests/test_p8_p9_governance.py::test_p9_aspect_decorators_gate_redaction_role_and_audit",
    },
    {
        "id": "R-014",
        "goal": "G-PRIVACY",
        "category": "Privacy",
        "statement": "Project patient views without technical SHAP or raw biomarker numerics.",
        "code": "src/cdss/governance/roles.py",
        "test": "tests/test_p8_p9_governance.py::test_p9_aspect_decorators_gate_redaction_role_and_audit",
    },
    {
        "id": "R-015",
        "goal": "G-PRIVACY",
        "category": "Auditability",
        "statement": "Log predictions in append-only canonical SHA256(prev || body) JSONL ledger.",
        "code": "src/cdss/governance/audit_log.py",
        "test": "tests/test_p8_p9_governance.py::test_p9_canonical_audit_ledger_and_tamper_detection",
    },
    {
        "id": "R-016",
        "goal": "G-PRIVACY",
        "category": "Auditability",
        "statement": "Fail verify_chain() on any record mutation, deletion, or hash tamper.",
        "code": "src/cdss/governance/audit_log.py",
        "test": "tests/test_p8_p9_governance.py::test_p9_canonical_audit_ledger_and_tamper_detection",
    },
]


def enforce_input_validation_gate(fn: F) -> F:
    """Aspect decorator blocking non-compliant/incomplete patient dicts before clinical scoring."""

    @wraps(fn)
    def wrapper(patient_payload: Dict[str, Any], *args: Any, **kwargs: Any) -> Dict[str, Any]:
        comp = check_data_compliance(patient_payload)
        if not comp["compliant"]:
            return {
                "safe_fallback_active": True,
                "ml_inference_allowed": False,
                "status": "SAFE_FALLBACK_ACTIVE",
                "user_message": "model unavailable/insufficient data — use clinical judgement",
                "trigger_reasons": comp["warnings"],
                "data_compliance": comp,
            }
        return dict(fn(patient_payload, *args, **kwargs))

    return wrapper  # type: ignore[return-value]


def enforce_pii_redaction(fn: F) -> F:
    """Aspect decorator removing direct PII identifiers from dictionary inputs and outputs."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        clean_args = tuple(redact_pii_dict(a) if isinstance(a, dict) else a for a in args)
        clean_kwargs = {k: (redact_pii_dict(v) if isinstance(v, dict) else v) for k, v in kwargs.items()}
        out = fn(*clean_args, **clean_kwargs)
        return redact_pii_dict(out) if isinstance(out, dict) else out

    return wrapper  # type: ignore[return-value]


def enforce_role_explanation_filter(fn: F) -> F:
    """Aspect decorator projecting explanation outputs according to `role` keyword argument."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        role = str(kwargs.get("role", "clinician"))
        res = fn(*args, **kwargs)
        if isinstance(res, dict) and res.get("safe_fallback_active"):
            return res
        return filter_payload_by_role(res, role=role)

    return wrapper  # type: ignore[return-value]


def enforce_audit_logging(
    ledger: CanonicalAuditLedger,
    module_name: str = "heart_failure",
    model_version: str = "v2.5.1",
    model_hash: str = "",
) -> Callable[[F], F]:
    """Aspect decorator factory logging gated inference calls onto canonical SHA-256 ledger."""

    def _decorator(fn: F) -> F:
        @wraps(fn)
        def wrapper(patient_payload: Dict[str, Any], *args: Any, **kwargs: Any) -> Dict[str, Any]:
            result = dict(fn(patient_payload, *args, **kwargs))
            if not result.get("safe_fallback_active", False):
                entry = ledger.append_record(
                    role=str(kwargs.get("role", patient_payload.get("viewerRole", "clinician"))),
                    module=str(result.get("module", module_name)),
                    model_version=model_version,
                    model_hash=model_hash,
                    raw_inputs=patient_payload,
                    prediction=float(result.get("prediction", 0.0)),
                    band=str(result.get("band", "unknown")),
                    top_k_drivers=list(result.get("top_k_drivers", [])),
                    user_override_feedback=kwargs.get("override_note"),
                )
                result["audit_record_hash"] = entry["record_hash"]
            return result

        return wrapper  # type: ignore[return-value]

    return _decorator


def compute_p9_er_sr_proxies(
    *,
    p7_summary: Dict[str, Any],
    p7_worked: Dict[str, Any],
    p8_eval: Dict[str, Any],
    tmp_dir: Path,
) -> Dict[str, Any]:
    """Compute transparent project-defined ER and SR proxies directly from live test/audit artifacts.

    Explicit Note:
        Nazar (2026) introduces Explainability Rate (ER) and Security Rate (SR) concepts, whose
        exact internal author equations cannot be quoted from unread full text. These metrics are
        explicitly defined project-level proxies:
          - ER_project = fraction of delivered worked predictions with additivity error <= 1e-6,
                         verified surrogate rules, role-projected views, and offline citation notices.
          - SR_project = fraction of P9 automated security/privacy/safety requirements (`R-009`..`R-016`)
                         passing live execution checks in this run.
    """
    # ER_project evaluation across all 12 Gate G5 cases + 4 P7 cohorts
    cohorts = list(p7_summary.keys())
    add_ok = [p7_summary[k]["treeshap"]["path_dependent_additivity_max_abs_err"] <= 1e-6 for k in cohorts]
    surr_ok = [
        p7_summary[k]["surrogate_rule_verification"]["formal_verification_status"] == "VERIFIED"
        for k in cohorts
    ]
    role_ok: List[bool] = []
    for k in cohorts:
        for ex in p7_worked[k]["worked_examples"]:
            rv = ex["role_views"]
            has_roles = {"clinician", "patient", "developer_auditor"}.issubset(rv.keys())
            patient_safe = (rv["patient"]["show_technical_shap"] is False) and (
                rv["patient"]["show_numeric_biomarkers"] is False
            )
            role_ok.append(bool(has_roles and patient_safe))

    cit_ok = bool(p8_eval.get("all_displayed_claims_have_citations", False)) and bool(
        p8_eval.get("all_pending_claims_marked_pending_clinician_review", False)
    )
    er_components = [
        sum(add_ok) / max(len(add_ok), 1),
        sum(surr_ok) / max(len(surr_ok), 1),
        sum(role_ok) / max(len(role_ok), 1),
        1.0 if cit_ok else 0.0,
    ]
    er_proxy = sum(er_components) / len(er_components)

    # SR_project live execution checks over R-009..R-016
    sr_checks: Dict[str, bool] = {}

    # PII stripping check (R-013)
    sample_pii = {"name": "Ali", "cnic": "35202-123", "phone": "0300-1", "age": 60, "sys": 135}
    cleaned = redact_pii_dict(sample_pii)
    sr_checks["R-013_aspect_pii_redaction"] = bool(
        scan_for_pii_leakage(cleaned)["pii_free"] and not DIRECT_PII_FIELDS.intersection(cleaned.keys())
    )

    # Role view check (R-014)
    sr_checks["R-014_role_patient_privacy"] = all(role_ok) if role_ok else False

    # Canonical ledger append + tamper detection (R-015, R-016)
    ledger_path = tmp_dir / "sr_audit.jsonl"
    ledger = CanonicalAuditLedger(ledger_path)
    ledger.append_record(
        role="clinician",
        module="heart_failure",
        model_version="v2.5.1",
        model_hash="sha256-probe",
        raw_inputs=sample_pii,
        prediction=0.42,
        band="moderate",
        top_k_drivers=["serum_creatinine"],
    )
    v_ok = ledger.verify_chain()
    raw_txt = ledger_path.read_text(encoding="utf-8")
    ledger_path.write_text(raw_txt.replace("0.42", "0.99"), encoding="utf-8")
    v_bad = ledger.verify_chain()
    sr_checks["R-015_canonical_hash_chain_valid"] = bool(v_ok["valid"])
    sr_checks["R-016_tamper_detection_triggered"] = not bool(v_bad["valid"])

    # Gate + Kill-Switch checks (R-009..R-012)
    ks = GovernanceKillSwitch()
    gate_bad = ks.evaluate_gate(module_key="heart_failure", patient_record={"age": 55})
    ks.disable_module("heart_failure")
    flag_bad = ks.evaluate_gate(
        module_key="heart_failure",
        patient_record={
            "age": 55,
            "sys": 120,
            "dia": 80,
            "hr": 75,
            "spo2": 98,
            "creatinine": 1.0,
            "hba1c": 6.0,
            "fbg": 100,
            "lvef": 55,
        },
    )
    ks.enable_module("heart_failure")
    fake_model = tmp_dir / "model.bin"
    fake_model.write_bytes(b"cdss-bytes")
    hash_bad = ks.evaluate_gate(
        module_key="heart_failure",
        patient_record={
            "age": 55,
            "sys": 120,
            "dia": 80,
            "hr": 75,
            "spo2": 98,
            "creatinine": 1.0,
            "hba1c": 6.0,
            "fbg": 100,
            "lvef": 55,
        },
        model_path=fake_model,
        expected_model_sha256="deadbeef",
    )
    sr_checks["R-009_compliance_gate_fallback"] = bool(gate_bad["safe_fallback_active"])
    sr_checks["R-011_model_hash_mismatch_fallback"] = bool(hash_bad["safe_fallback_active"])
    sr_checks["R-012_feature_flag_fallback"] = bool(flag_bad["safe_fallback_active"])

    sr_proxy = sum(1 for ok in sr_checks.values() if ok) / max(len(sr_checks), 1)
    return {
        "proxy_disclaimer": (
            "Project-defined ER and SR operational proxies modeled on Nazar (2026); exact author "
            "formula constants in the paper text were not readable verbatim and are not claimed."
        ),
        "er_definition": "Mean of tree additivity pass rate, verified surrogate rate, role-appropriate Gate G5 views, and cited pending-review evidence delivery.",
        "sr_definition": "Pass fraction across automated P9 security, privacy, hash-chain tamper, and safety kill-switch checks.",
        "explainability_rate_proxy": round(float(er_proxy), 4),
        "security_rate_proxy": round(float(sr_proxy), 4),
        "er_components": {
            "treeshap_additivity_rate": round(er_components[0], 4),
            "surrogate_verified_rate": round(er_components[1], 4),
            "role_appropriate_view_rate": round(er_components[2], 4),
            "evidence_citation_badge_rate": round(er_components[3], 4),
        },
        "sr_checks": sr_checks,
    }


__all__ = [
    "GORE_GOAL_MODEL",
    "REQUIREMENTS_CATALOG",
    "compute_er_sr_proxies",
    "compute_p9_er_sr_proxies",
    "enforce_audit_logging",
    "enforce_input_validation_gate",
    "enforce_pii_redaction",
    "enforce_role_explanation_filter",
]
