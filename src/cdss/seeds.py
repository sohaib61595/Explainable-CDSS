"""Deterministic seed utilities for CPU-only reproducibility (Operating Rule #8, §4).

Purpose:
    Sets and retrieves the single global random seed defined in `configs/global.yaml`.
Why:
    Ensures every stochastic split, bootstrap resample, and model fit receives an explicit seed.
"""

import os
import random
from typing import Optional

import numpy as np

from cdss.config import get_global_config


def get_global_seed() -> int:
    """Return the global integer seed configured in `configs/global.yaml`.

    Purpose:
        Reads the project's canonical RNG seed without hard-coding integers across modules.
    Why:
        Satisfies Operating Rule #8 and §5 no-magic-numbers standard.

    Args:
        None.

    Returns:
        Configured global integer random seed (default `42`).

    Raises:
        KeyError: If `reproducibility.seed` is missing from global YAML.

    Example:
        >>> seed = get_global_seed()
    """
    cfg = get_global_config()
    return int(cfg["reproducibility"]["seed"])


def set_global_seed(seed: Optional[int] = None) -> int:
    """Set Python `random`, `PYTHONHASHSEED`, and NumPy RNG states deterministically.

    Purpose:
        Guarantees repeatable offline execution across cross-validation and unit tests.
    Why:
        Required by Operating Rule #8 (CPU reproducibility).

    Args:
        seed: Optional explicit seed; falls back to `get_global_seed()` when `None`.

    Returns:
        The integer seed applied to RNG backends.

    Raises:
        ValueError: If a negative seed is supplied.

    Example:
        >>> applied = set_global_seed(42)
    """
    resolved = get_global_seed() if seed is None else int(seed)
    if resolved < 0:
        raise ValueError(f"Seed must be non-negative; got {resolved}.")
    os.environ["PYTHONHASHSEED"] = str(resolved)
    random.seed(resolved)
    np.random.seed(resolved)
    return resolved
