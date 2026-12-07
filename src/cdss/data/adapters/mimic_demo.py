"""MIMIC-IV Clinical Database Demo (ODbL 1.0) relational adapter wrapper (`cdss.data.adapters`, §3.5, §4).

Purpose:
    Re-exports `MimicDemoRelationalAdapter` inside the canonical `cdss.data.adapters` namespace.
Why:
    Exercises relational joins, lab dictionary lookups, ICD-10 trajectories, and FHIR export without headline modeling.
"""

from src.adapters.mimic_demo_adapter import MimicDemoRelationalAdapter

__all__ = ["MimicDemoRelationalAdapter"]
