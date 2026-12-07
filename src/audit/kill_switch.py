"""
Clinical Safety Kill-Switch & Fallback Controller (L8).
Literature trace: Schwarz 2025 — clinical ML audits must implement operational
kill-switches and graceful safe-fallback mechanisms when compliance, model integrity,
or manual clinician override triggers.
"""

from src.data.missingness import check_data_compliance


class KillSwitchController:
    def __init__(self, manual_override: bool = False):
        self.manual_override = manual_override

    def evaluate(self, patient_record: dict, loaded_models: dict, expected_keys=None) -> dict:
        if expected_keys is None:
            expected_keys = ["chronic_kidney_disease", "early_stage_diabetes", "pakistan_heart_failure", "triage_acuity"]

        compliance = check_data_compliance(patient_record)
        missing_models = [k for k in expected_keys if k not in (loaded_models or {})]

        reasons = []
        if self.manual_override or bool(patient_record.get("killSwitchActive", False)):
            reasons.append("Clinician manual safety kill-switch activated.")
        if not compliance["compliant"]:
            reasons.extend(compliance["warnings"])
        if missing_models:
            reasons.append(f"Missing or unverified model artifacts: {', '.join(missing_models)}")

        if reasons:
            return {
                "safe_fallback_active": True,
                "ml_inference_allowed": False,
                "status": "SAFE_FALLBACK_ACTIVE",
                "trigger_reasons": reasons,
                "compliance": compliance,
                "fallback_guidance": (
                    "ML risk scoring suppressed for clinical safety (§9 & L8 Kill-Switch). "
                    "Rely directly on bedside vital signs, physical exam, and clinical judgment."
                ),
            }

        return {
            "safe_fallback_active": False,
            "ml_inference_allowed": True,
            "status": compliance["status"],
            "trigger_reasons": [],
            "compliance": compliance,
        }
