"""Curated evidence card loader & lookup helpers (`cdss.evidence.cards`, L5, §4).

Purpose:
    Loads validated guideline cards from `configs/evidence_cards.json` safely.
Why:
    Keeps evidence citations traceable, versioned, and non-prescriptive (§9).
"""

import json
from typing import Any, Dict, List

from cdss.config import PROJECT_ROOT


def load_evidence_cards() -> List[Dict[str, Any]]:
    """Load all verified offline evidence cards from `configs/evidence_cards.json`.

    Purpose:
        Provides read-only access to structured evidence cards indexed by condition and driver tags.
    Why:
        Supports deterministic L5 evidence grounding and UI verification checks.

    Args:
        None.

    Returns:
        List of guideline evidence card dictionaries.

    Raises:
        FileNotFoundError: If `configs/evidence_cards.json` does not exist.

    Example:
        >>> cards = load_evidence_cards()
    """
    path = PROJECT_ROOT / "configs" / "evidence_cards.json"
    if not path.exists():
        raise FileNotFoundError(f"Evidence cards JSON not found: {path}")
    return list(json.loads(path.read_text(encoding="utf-8")))
