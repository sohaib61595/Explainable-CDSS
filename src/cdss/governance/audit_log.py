"""Append-only cryptographic hash-chained JSONL ledger (`cdss.governance.audit_log`, §6 P9, §4).

Purpose:
    Implements canonical JSON SHA-256 hash chaining (`hash_i = SHA256(hash_{i-1} || canonical_json(record))`)
    capturing timestamp, role, module, model version/hash, input hash, policy-controlled non-identifying
    feature snapshot, prediction, band, top-k drivers, and clinician override/feedback, alongside `verify_chain()`.
Why:
    Preserves a tamper-evident, zero-PII accountability trail for offline BHU consultations (P9, Gate G6).
"""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from cdss.config import get_global_config
from src.audit.hash_chain import AuditChain
from src.audit.privacy_aspect import DIRECT_PII_FIELDS, redact_pii_dict

GENESIS_HASH: str = "0" * 64


def canonical_json(record: Dict[str, Any]) -> str:
    """Serialize dictionary deterministically with sorted keys and compact UTF-8 separators."""
    return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_non_identifying_snapshot(
    raw_inputs: Dict[str, Any],
    allowed_fields: Optional[Sequence[str]] = None,
    max_fields: Optional[int] = None,
) -> Dict[str, Any]:
    """Strip direct PII keys and restrict snapshot under config/policy bounds before audit logging."""
    stripped = redact_pii_dict(raw_inputs or {})
    cap = (
        int(get_global_config().get("governance", {}).get("max_snapshot_fields", 24))
        if max_fields is None
        else int(max_fields)
    )
    allowed_set = {f.lower() for f in allowed_fields} if allowed_fields is not None else None
    snapshot: Dict[str, Any] = {}
    for key in sorted(stripped.keys()):
        if str(key).strip().lower() in DIRECT_PII_FIELDS:
            continue
        if allowed_set is not None and str(key).strip().lower() not in allowed_set:
            continue
        if len(snapshot) >= cap:
            break
        val = stripped[key]
        if isinstance(val, (int, float, bool, str)) or val is None:
            snapshot[str(key)] = val
    return snapshot


class CanonicalAuditLedger:
    """Append-only canonical hash-chained JSONL audit log verifying `SHA256(prev || canonical_json)`."""

    def __init__(self, log_path: Path | str) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def _read_records(self) -> List[Dict[str, Any]]:
        if not self.log_path.exists():
            return []
        out: List[Dict[str, Any]] = []
        for raw in self.log_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line:
                out.append(dict(json.loads(line)))
        return out

    def append_record(
        self,
        *,
        role: str,
        module: str,
        model_version: str,
        model_hash: str,
        raw_inputs: Dict[str, Any],
        prediction: float,
        band: str,
        top_k_drivers: Sequence[Any],
        user_override_feedback: Optional[str] = None,
        allowed_snapshot_fields: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Append one tamper-evident block to the JSONL ledger without modifying earlier lines."""
        existing = self._read_records()
        prev_hash = str(existing[-1]["record_hash"]) if existing else GENESIS_HASH
        idx = len(existing) + 1

        input_hash = _sha256_text(canonical_json(dict(sorted(raw_inputs.items()))))
        snapshot = build_non_identifying_snapshot(raw_inputs, allowed_fields=allowed_snapshot_fields)
        drivers_norm = [
            (str(d.get("feature")) if isinstance(d, dict) else str(d)) for d in list(top_k_drivers)[:5]
        ]

        body: Dict[str, Any] = {
            "record_index": idx,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "role": str(role).strip().lower(),
            "module": str(module),
            "model_version": str(model_version),
            "model_hash": str(model_hash),
            "input_hash": input_hash,
            "non_identifying_snapshot": snapshot,
            "prediction": round(float(prediction), 6),
            "band": str(band),
            "top_k_drivers": drivers_norm,
            "user_override_feedback": (
                None if user_override_feedback is None else str(user_override_feedback)
            ),
            "prev_hash": prev_hash,
        }
        record_hash = _sha256_text(prev_hash + canonical_json(body))
        full_entry = dict(body)
        full_entry["record_hash"] = record_hash

        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(canonical_json(full_entry) + "\n")
        return full_entry

    def append_feedback_override(
        self,
        *,
        role: str,
        module: str,
        model_version: str,
        model_hash: str,
        raw_inputs: Dict[str, Any],
        prediction: float,
        band: str,
        top_k_drivers: Sequence[Any],
        override_note: str,
    ) -> Dict[str, Any]:
        """Append a non-destructive clinician feedback / override event referencing prior state."""
        return self.append_record(
            role=role,
            module=module,
            model_version=model_version,
            model_hash=model_hash,
            raw_inputs=raw_inputs,
            prediction=prediction,
            band=band,
            top_k_drivers=top_k_drivers,
            user_override_feedback=override_note,
        )

    def verify_chain(self) -> Dict[str, Any]:
        """Verify every block's `prev_hash` linkage and `SHA256(prev || canonical_json)` signature."""
        if not self.log_path.exists():
            return {"valid": True, "total_records": 0, "chain_tip": GENESIS_HASH, "message": "Empty ledger."}

        expected_prev = GENESIS_HASH
        records = self._read_records()
        for expected_idx, entry in enumerate(records, start=1):
            if int(entry.get("record_index", -1)) != expected_idx:
                return {
                    "valid": False,
                    "failed_index": expected_idx,
                    "error": f"Record index mismatch (expected {expected_idx}).",
                }
            if str(entry.get("prev_hash", "")) != expected_prev:
                return {
                    "valid": False,
                    "failed_index": expected_idx,
                    "error": "Previous hash chain linkage broken.",
                }
            body = {k: v for k, v in entry.items() if k != "record_hash"}
            recomputed = _sha256_text(expected_prev + canonical_json(body))
            if str(entry.get("record_hash", "")) != recomputed:
                return {
                    "valid": False,
                    "failed_index": expected_idx,
                    "error": "Canonical SHA-256 record tampering detected.",
                }
            expected_prev = str(entry["record_hash"])

        return {"valid": True, "total_records": len(records), "chain_tip": expected_prev}


__all__ = [
    "AuditChain",
    "CanonicalAuditLedger",
    "GENESIS_HASH",
    "build_non_identifying_snapshot",
    "canonical_json",
]
