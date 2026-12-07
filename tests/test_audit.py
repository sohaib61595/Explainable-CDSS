"""
Unit tests for cryptographic SHA-256 hash chaining and tamper detection (§6 P9).
"""

import os
import tempfile
from src.audit.hash_chain import AuditChain

def test_hash_chain_creation_and_verification():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = os.path.join(tmpdir, "test_audit.jsonl")
        chain = AuditChain(log_file)

        # Log first entry
        entry1 = chain.log_inference(
            model_id="chronic_kidney_disease",
            non_identifying_features={"age": 58, "sc": 1.8, "bp": 140},
            calibrated_risk=0.85,
            risk_stratum="High Risk",
            top_drivers=["Serum Creatinine", "Blood Pressure"]
        )
        assert entry1["entry_id"] == 1
        assert entry1["previous_hash"] == "GENESIS_CDSS_V2.4"

        # Log second entry
        entry2 = chain.log_inference(
            model_id="heart_failure",
            non_identifying_features={"age": 62, "lvef": 35, "creatinine": 2.1},
            calibrated_risk=0.68,
            risk_stratum="High Risk",
            top_drivers=["LVEF", "Creatinine"]
        )
        assert entry2["entry_id"] == 2
        assert entry2["previous_hash"] == entry1["current_hash"]

        # Verify valid chain
        result = chain.verify_integrity()
        assert result["valid"] is True
        assert result["total_blocks"] == 2

def test_tamper_detection():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = os.path.join(tmpdir, "test_audit.jsonl")
        chain = AuditChain(log_file)

        chain.log_inference("m1", {"x": 1}, 0.5, "Moderate", ["x"])
        chain.log_inference("m2", {"x": 2}, 0.7, "High", ["x"])

        # Tamper with the file
        with open(log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # Modify first line's risk value
        tampered_line = lines[0].replace('"calibrated_risk": 0.5', '"calibrated_risk": 0.1')
        lines[0] = tampered_line

        with open(log_file, "w", encoding="utf-8") as f:
            f.writelines(lines)

        result = chain.verify_integrity()
        assert result["valid"] is False
        assert "tampering detected" in result["error"].lower()
