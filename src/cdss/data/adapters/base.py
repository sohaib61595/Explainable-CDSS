"""Base dataset adapter alias under `cdss.data.adapters.base` (§2.2, §4).

Purpose:
    Exports `DatasetAdapter` and `ConfigDrivenDiseaseAdapter` cleanly inside `cdss`.
Why:
    Satisfies §2.2 plug-in adapter interface and `D-005` modular cohort architecture.
"""

from src.core.adapter import ConfigDrivenDiseaseAdapter, DatasetAdapter

BaseDiseaseAdapter = DatasetAdapter

__all__ = ["BaseDiseaseAdapter", "ConfigDrivenDiseaseAdapter"]
