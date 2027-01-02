"""Interpretable-CDSS canonical package namespace (§4).

Purpose:
    Exposes the modular, CPU-only, leakage-free clinical decision support library (`cdss`).
Why:
    Satisfies §4 repository layout and §2.2 plug-in architecture while preserving the
    React + FastAPI Windows desktop runtime (`D-008`, `D-016`).
"""

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_VERSION_PATH = _ROOT / "VERSION" if (_ROOT / "VERSION").exists() else _ROOT / "docs" / "VERSION"
__version__: str = _VERSION_PATH.read_text(encoding="utf-8").strip() if _VERSION_PATH.exists() else "2.5.1"
__all__ = ["__version__"]
