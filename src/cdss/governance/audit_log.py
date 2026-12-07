"""Cryptographic SHA-256 hash-chained audit ledger (`cdss.governance.audit_log`, §6 P9, §4).

Purpose:
    Re-exports `AuditChain` for tamper-evident non-identifying local inference logging.
Why:
    Preserves zero-PII accountability trail in offline clinic deployments (`Rule #10`).
"""

from src.audit.hash_chain import AuditChain

__all__ = ["AuditChain"]
