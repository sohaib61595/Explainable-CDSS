"""
Cryptographic Hash-Chained Audit Log Module (§6 P9)
Privacy by Design: No patient identifiers are stored.
Stores immutable SHA-256 hash chains of clinical decision telemetry.
"""

import os
import json
import hashlib
from datetime import datetime, timezone

from src.audit.privacy_aspect import redact_pii_dict

def compute_sha256(data_str: str) -> str:
    return hashlib.sha256(data_str.encode("utf-8")).hexdigest()

class AuditChain:
    def __init__(self, log_path: str):
        self.log_path = log_path
        os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)

    def _get_last_entry(self):
        if not os.path.exists(self.log_path):
            return None
        last_line = None
        with open(self.log_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    last_line = line
        if last_line:
            return json.loads(last_line)
        return None

    def log_inference(self, model_id: str, non_identifying_features: dict, calibrated_risk: float, risk_stratum: str, top_drivers: list):
        """
        Appends an immutable block to the hash-chained audit log.
        """
        last_entry = self._get_last_entry()
        prev_hash = last_entry["current_hash"] if last_entry else "GENESIS_CDSS_V2.4"
        entry_id = (last_entry["entry_id"] + 1) if last_entry else 1

        timestamp = datetime.now(timezone.utc).isoformat()

        # Aspect-oriented privacy redaction prior to hashing & persistence (L7)
        safe_features = redact_pii_dict(non_identifying_features)
        telemetry_json = json.dumps(safe_features, sort_keys=True)
        telemetry_digest = compute_sha256(telemetry_json)

        # Block payload for hash
        payload_for_hash = f"{entry_id}|{timestamp}|{prev_hash}|{model_id}|{telemetry_digest}|{calibrated_risk}|{risk_stratum}"
        current_hash = compute_sha256(payload_for_hash)

        entry = {
            "entry_id": entry_id,
            "timestamp_utc": timestamp,
            "previous_hash": prev_hash,
            "model_id": model_id,
            "telemetry_digest": telemetry_digest,
            "calibrated_risk": round(float(calibrated_risk), 4),
            "risk_stratum": risk_stratum,
            "top_drivers": top_drivers[:3],
            "current_hash": current_hash
        }

        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

        return entry

    def verify_integrity(self) -> dict:
        """
        Validates the complete chain from genesis block to tip.
        """
        if not os.path.exists(self.log_path):
            return {"valid": True, "total_blocks": 0, "message": "Log file empty."}

        expected_prev = "GENESIS_CDSS_V2.4"
        total = 0

        with open(self.log_path, "r", encoding="utf-8") as f:
            for idx, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                entry = json.loads(line)
                total += 1

                if entry["previous_hash"] != expected_prev:
                    return {
                        "valid": False,
                        "failed_block_id": entry["entry_id"],
                        "error": "Previous hash mismatch"
                    }

                payload_for_hash = f"{entry['entry_id']}|{entry['timestamp_utc']}|{entry['previous_hash']}|{entry['model_id']}|{entry['telemetry_digest']}|{entry['calibrated_risk']}|{entry['risk_stratum']}"
                recomputed = compute_sha256(payload_for_hash)

                if entry["current_hash"] != recomputed:
                    return {
                        "valid": False,
                        "failed_block_id": entry["entry_id"],
                        "error": "Block hash tampering detected"
                    }

                expected_prev = entry["current_hash"]

        return {"valid": True, "total_blocks": total, "chain_tip": expected_prev}
