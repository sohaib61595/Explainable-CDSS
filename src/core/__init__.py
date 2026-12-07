"""Core plug-in abstractions for dataset-agnostic Clinical Decision Support (§2.2)."""

from src.core.adapter import DatasetAdapter, ConfigDrivenDiseaseAdapter, ClinicalExpectation, InputFieldMeta
from src.core.model_spec import ModelSpec, get_default_model_specs
from src.core.disease_module import DiseaseModule

__all__ = [
    "DatasetAdapter",
    "ConfigDrivenDiseaseAdapter",
    "ClinicalExpectation",
    "InputFieldMeta",
    "ModelSpec",
    "get_default_model_specs",
    "DiseaseModule",
]
