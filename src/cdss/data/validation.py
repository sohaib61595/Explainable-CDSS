"""Pre-inference clinical plausibility validation under `cdss.data.validation` (L3, §3.4, §4).

Purpose:
    Re-exports patient compliance gate (`check_data_compliance`) checking missingness and bounds.
Why:
    Prevents 0.87->0.50 accuracy collapse on missing/out-of-range intake telemetry (`Nazar 2026`).
"""

from typing import Any, Dict, List, Optional

from src.data.missingness import check_data_compliance


def validate_patient_telemetry(
    record: Dict[str, Any],
    required_fields: Optional[List[str]] = None,
    max_missing_fraction: Optional[float] = None,
) -> Dict[str, Any]:
    """Validate physiological plausibility and completeness of a single patient intake payload.

    Purpose:
        Executes L3 pre-inference data-compliance gating.
    Why:
        Enforces safe fallback trigger whenever >50% core vitals are missing or values violate bounds.

    Args:
        record: Intake dictionary of vital signs and lab markers.
        required_fields: Optional override of mandatory telemetry fields.
        max_missing_fraction: Optional missing fraction ceiling before blocking ML output.

    Returns:
        Compliance status dictionary (`compliant`, `status`, `warnings`, `out_of_range`).

    Raises:
        None.

    Example:
        >>> res = validate_patient_telemetry({"age": 55, "sys": 120, "dia": 80, "hr": 75, "spo2": 98, "creatinine": 1.0, "hba1c": 5.5, "fbg": 95, "lvef": 55})
    """
    return check_data_compliance(
        patient_record=record,
        required_fields=required_fields,
        max_missing_fraction=max_missing_fraction,
    )
