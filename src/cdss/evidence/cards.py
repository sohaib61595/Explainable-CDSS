"""Curated P8 evidence card validator & YAML/JSON loader (`cdss.evidence.cards`, L5, §4, P8).

Purpose:
    Validates structured evidence cards loaded from `src/cdss/evidence/kb/*.yaml` (enforcing <= 40-word
    paraphrase bounds or explicit `TODO-VERIFY` stubs) while retaining JSON compatibility helpers.
Why:
    Keeps offline guideline claims auditable, paraphrased, cited, and flagged `"pending clinician review"`
    until a human clinician updates `verified_by`.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, model_validator
import yaml

from cdss.config import PROJECT_ROOT

KB_DIR: Path = Path(__file__).resolve().parent / "kb"


class EvidenceCardSpec(BaseModel):
    """Pydantic schema enforcing P8 evidence card fields and <= 40-word paraphrase cap."""

    id: str = Field(min_length=2)
    topic: str = Field(min_length=3)
    linked_features: List[str] = Field(default_factory=list)
    clinical_synonyms: List[str] = Field(default_factory=list)
    claim_paraphrase: str = Field(min_length=3)
    source_title: str = Field(min_length=3)
    source_org: str = Field(min_length=2)
    year: int = Field(ge=1990, le=2100)
    url_or_doi: str = Field(min_length=3)
    evidence_level: str = Field(min_length=2)
    last_checked: str = Field(min_length=4)
    verified_by: str = "pending"

    @model_validator(mode="after")
    def _validate_paraphrase_word_limit(self) -> "EvidenceCardSpec":
        text = self.claim_paraphrase.strip()
        if text != "TODO-VERIFY":
            words = [w for w in text.split() if w]
            if len(words) > 40:
                raise ValueError(
                    f"Evidence card {self.id} claim_paraphrase exceeds 40 words ({len(words)} words)."
                )
        return self

    @property
    def is_stub(self) -> bool:
        """Return True when card represents an unopened guideline stub awaiting verification."""
        return self.claim_paraphrase.strip() == "TODO-VERIFY"

    @property
    def review_status_label(self) -> str:
        """Return mandatory clinician review disclosure unless verified by an identified human reviewer."""
        vb = str(self.verified_by).strip()
        if not vb or vb.lower() == "pending":
            return "pending clinician review"
        return f"verified by {vb}"


def load_kb_evidence_cards(
    kb_dir: Optional[Path] = None,
    include_stubs: bool = True,
) -> List[EvidenceCardSpec]:
    """Load and validate all YAML evidence cards under `src/cdss/evidence/kb/*.yaml`.

    Purpose:
        Reads structured per-guideline YAML files deterministically sorted by filename and card `id`.
    Why:
        Replaces unvalidated free-text citations with auditable <= 40-word paraphrased evidence cards.

    Args:
        kb_dir: Optional override directory containing `*.yaml` evidence card lists.
        include_stubs: Include unopened `TODO-VERIFY` stubs when True.

    Returns:
        Sorted list of validated `EvidenceCardSpec` objects.

    Raises:
        FileNotFoundError: If `kb_dir` does not exist.
        ValueError: If any card violates the P8 schema or 40-word paraphrase constraint.
    """
    target_dir = KB_DIR if kb_dir is None else kb_dir
    if not target_dir.exists():
        raise FileNotFoundError(f"Evidence KB directory not found: {target_dir}")

    specs: List[EvidenceCardSpec] = []
    for yaml_path in sorted(target_dir.glob("*.yaml")):
        raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        # Skip metadata index files such as `guidelines.yaml`
        if isinstance(raw, dict):
            entries = raw.get("cards", [])
        elif isinstance(raw, list):
            entries = raw
        else:
            entries = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            card = EvidenceCardSpec(**entry)
            if include_stubs or not card.is_stub:
                specs.append(card)

    specs.sort(key=lambda c: c.id)
    return specs


def load_evidence_cards() -> List[Dict[str, Any]]:
    """Load legacy JSON guideline evidence cards from `configs/evidence_cards.json`."""
    path = PROJECT_ROOT / "configs" / "evidence_cards.json"
    if not path.exists():
        raise FileNotFoundError(f"Evidence cards JSON not found: {path}")
    return list(json.loads(path.read_text(encoding="utf-8")))


__all__ = ["EvidenceCardSpec", "KB_DIR", "load_evidence_cards", "load_kb_evidence_cards"]
