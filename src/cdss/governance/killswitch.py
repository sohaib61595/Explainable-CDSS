"""Safety kill-switch & safe fallback controller (`cdss.governance.killswitch`, L8, §4).

Purpose:
    Re-exports `KillSwitchController` enforcing compliance-gated fallback suppression of ML outputs.
Why:
    Ensures unsafe/out-of-range inputs or manual triggers halt risk scoring safely (Schwarz 2025).
"""

from src.audit.kill_switch import KillSwitchController

__all__ = ["KillSwitchController"]
