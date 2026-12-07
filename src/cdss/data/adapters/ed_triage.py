"""ED Triage [SYNTHETIC] (MIMIC-IV-ED Demo augmented cohort) adapter (`cdss.data.adapters`, §3.4, §4).

Purpose:
    Instantiates the `ed_triage` adapter with strict leakage deny-list and synthetic provenance marker.
Why:
    Prevents `subject_id`, `stay_id`, and `acuity` leaks (`D-012`, `D-013`) while marking all ED outputs SYNTHETIC.
"""

from pathlib import Path
from typing import Optional

from cdss.config import CONFIGS_DIR, PROJECT_ROOT
from src.core.adapter import ConfigDrivenDiseaseAdapter


def get_ed_triage_adapter(base_dir: Optional[Path] = None) -> ConfigDrivenDiseaseAdapter:
    """Return configured adapter for `ed_triage` (`configs/datasets/ed_triage.yaml`).

    Purpose:
        Loads headerless ED triage stays cleanly without identifier leakage.
    Why:
        Supports §3.4 synthetic pipeline validation and lineage-grouped CV evaluation.

    Args:
        base_dir: Optional project root directory override.

    Returns:
        Configured `ConfigDrivenDiseaseAdapter` for synthetic ED triage.

    Raises:
        FileNotFoundError: If YAML spec or raw `triage.csv` is absent.

    Example:
        >>> adapter = get_ed_triage_adapter()
    """
    root = PROJECT_ROOT if base_dir is None else base_dir
    cfg = (
        root / "configs" / "datasets" / "ed_triage.yaml"
        if base_dir is not None
        else CONFIGS_DIR / "datasets" / "ed_triage.yaml"
    )
    return ConfigDrivenDiseaseAdapter(str(cfg), base_dir=str(root))
