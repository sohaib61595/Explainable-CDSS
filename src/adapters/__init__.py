"""Plug-in adapter discovery registry (§2.2)."""

from src.adapters.registry import load_all_adapters, get_combined_ui_form_metadata

__all__ = ["load_all_adapters", "get_combined_ui_form_metadata"]
