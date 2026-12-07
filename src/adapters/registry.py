"""
Auto-Discovery Adapter Registry (§2.2).
Discovers every YAML spec in configs/diseases/*.yaml without hardcoded disease branches.
Adding a new disease = dropping one YAML file in configs/diseases/ (+ custom adapter if needed).
"""

import os
import glob
from typing import Dict, List, Optional, Any

from src.core.adapter import ConfigDrivenDiseaseAdapter


def load_all_adapters(
    diseases_dir: Optional[str] = None, base_dir: Optional[str] = None
) -> Dict[str, ConfigDrivenDiseaseAdapter]:
    if base_dir is None:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if diseases_dir is None:
        diseases_dir = os.path.join(base_dir, "configs", "diseases")

    adapters: Dict[str, ConfigDrivenDiseaseAdapter] = {}
    for yml in sorted(glob.glob(os.path.join(diseases_dir, "*.yaml"))):
        adapter = ConfigDrivenDiseaseAdapter(yml, base_dir=base_dir)
        adapters[adapter.disease_id] = adapter
    return adapters


def get_combined_ui_form_metadata(adapters: Optional[Dict[str, ConfigDrivenDiseaseAdapter]] = None) -> Dict[str, Any]:
    """
    Merges input_form_metadata across all registered adapters into deduplicated canonical
    field specs alongside per-disease adapter definitions for dynamic UI generation (§2.2.4).
    """
    if adapters is None:
        adapters = load_all_adapters()

    merged_fields: Dict[str, Dict[str, Any]] = {}
    disease_metas: List[Dict[str, Any]] = []

    for adapter in adapters.values():
        meta = adapter.to_ui_metadata()
        disease_metas.append(meta)
        for field in meta["input_form_metadata"]:
            key = field["key"]
            if key not in merged_fields:
                merged_fields[key] = dict(field)
                merged_fields[key]["used_by_diseases"] = [adapter.disease_id]
            else:
                merged_fields[key]["used_by_diseases"].append(adapter.disease_id)

    return {
        "disjoint_cohorts_disclosure": (
            "Modular Multi-Disease Architecture (§2.1 #4): Each condition is modeled by an "
            "independent pipeline trained on its own disjoint clinical cohort (no patient overlaps "
            "between CKD, Diabetes, Pakistan Heart Failure, and ED Triage). Results are aligned "
            "horizontally in one panel rather than via a joint multi-label classifier."
        ),
        "diseases": disease_metas,
        "form_fields": list(merged_fields.values()),
    }
