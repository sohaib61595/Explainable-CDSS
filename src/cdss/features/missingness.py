"""Train-fold missingness filter & missingness-indicator utilities (`cdss.features.missingness`, L3, §4).

Purpose:
    Re-exports `MissingnessThresholdFilter` fitted strictly on training folds inside sklearn Pipelines.
Why:
    Prevents high-missingness spurious correlation while retaining clinical missingness informative flags (Li 2025).
"""

from src.data.missingness import MissingnessThresholdFilter, PLAUSIBILITY_RANGES

__all__ = ["MissingnessThresholdFilter", "PLAUSIBILITY_RANGES"]
