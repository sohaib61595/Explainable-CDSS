"""Reference ICD-10 mapping lookup for multimorbidity panels (`cdss.interop.icd10`, L11, §3.5, §4).

Purpose:
    Maps configured condition adapters cleanly to reference ICD-10 labels marked for clinician verification.
Why:
    Supports Aiosa (2023) multimorbidity trajectories (`L11`) without making autonomous diagnostic claims (§9).
"""

from typing import Dict

from cdss.data.registry import load_registered_adapters


def get_reference_icd10_map() -> Dict[str, str]:
    """Load configured `icd10_reference` strings across registered disease adapters.

    Purpose:
        Reads ICD-10 reference codes directly from `configs/datasets/*.yaml`.
    Why:
        Avoids duplicated hardcoded clinical coding tables (`§5`).

    Args:
        None.

    Returns:
        Dictionary mapping `disease_id` -> `icd10_reference` string.

    Raises:
        FileNotFoundError: If dataset configs directory is missing.

    Example:
        >>> codes = get_reference_icd10_map()
    """
    adapters = load_registered_adapters(use_canonical_dir=True)
    return {tid: adapter.icd10_reference for tid, adapter in adapters.items()}
