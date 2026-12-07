"""Scoped formal surrogate rule tree extraction & verification (`cdss.explain.surrogate_rules`, L6, §4).

Purpose:
    Re-exports shallow depth-3 surrogate distillation, rule completeness/conflict checks, and instance rules.
Why:
    Provides traceable formal guarantees (`Khan 2024` scoped) in pre-scaled clinical units (`ADR-004`).
"""

from src.models.surrogate_rules import distill_and_verify_surrogate, explain_instance_surrogate_rule

__all__ = ["distill_and_verify_surrogate", "explain_instance_surrogate_rule"]
