"""Dataset adapter abstractions & disease implementations (`cdss.data.adapters`, §2.2 & §4)."""

from cdss.data.adapters.base import BaseDiseaseAdapter
from cdss.data.adapters.ckd import get_ckd_adapter
from cdss.data.adapters.diabetes_early import get_diabetes_early_adapter
from cdss.data.adapters.ed_triage import get_ed_triage_adapter
from cdss.data.adapters.heart_failure import get_heart_failure_adapter
from cdss.data.adapters.mimic_demo import MimicDemoRelationalAdapter

__all__ = [
    "BaseDiseaseAdapter",
    "get_heart_failure_adapter",
    "get_diabetes_early_adapter",
    "get_ckd_adapter",
    "get_ed_triage_adapter",
    "MimicDemoRelationalAdapter",
]
