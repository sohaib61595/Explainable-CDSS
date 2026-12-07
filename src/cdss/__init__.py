"""Interpretable-CDSS canonical package namespace (§4).

Purpose:
    Exposes the modular, CPU-only, leakage-free clinical decision support library (`cdss`).
Why:
    Satisfies §4 repository layout and §2.2 plug-in architecture while preserving the
    React + FastAPI Windows desktop runtime (`D-008`, `D-016`).
"""

from pathlib import Path

__version__: str = (
    (Path(__file__).resolve().parents[2] / "docs" / "VERSION").read_text(encoding="utf-8").strip()
)
__all__ = ["__version__"]
