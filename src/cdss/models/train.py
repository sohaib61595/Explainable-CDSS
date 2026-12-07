"""Canonical training & plug-in audit orchestrator wrappers (`cdss.models.train`, §4).

Purpose:
    Re-exports end-to-end training (`train_all_models`) and plug-in audit packaging (`run_plug_in_audits`).
Why:
    Allows invoking verified CPU training pipelines cleanly from `cdss.models.train`.
"""

from src.models.plug_in_audits import run_plug_in_audits
from src.models.train import train_all_models

__all__ = ["train_all_models", "run_plug_in_audits"]
