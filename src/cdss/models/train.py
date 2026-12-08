"""Canonical training, P5 multi-seed 1-SE selection & plug-in audit orchestrator (`cdss.models.train`, §4, P5).

Purpose:
    Exposes P5 (`run_p5_training`) alongside core UI/XAI pipeline training (`train_all_models`) and
    plug-in audit packaging (`run_plug_in_audits`).
"""

from cdss.models.p5_trainer import run_p5_training
from src.models.plug_in_audits import run_plug_in_audits
from src.models.train import train_all_models

__all__ = ["run_p5_training", "run_plug_in_audits", "train_all_models"]
