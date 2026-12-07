"""Bilingual UI localization loader and summary card helpers (`cdss.app.components`, §4).

Purpose:
    Loads EN/Urdu i18n bundles and formats safe non-prescriptive risk summary dicts.
Why:
    Supports dynamic UI localization (`§2.2.4`) shared across web/desktop layers.
"""

from pathlib import Path
from typing import Any, Dict

from cdss.config import load_yaml_config

I18N_DIR: Path = Path(__file__).resolve().parent / "i18n"


def load_i18n_bundle(lang: str = "en") -> Dict[str, Any]:
    """Load localization YAML dictionary (`en` or `ur`) safely.

    Purpose:
        Provides localized disclaimers, app titles, and kill-switch banners.
    Why:
        Enforces bilingual clinical communication (`L7`, §2.2.4) without hardcoded strings.

    Args:
        lang: Two-letter language code (`"en"` or `"ur"`).

    Returns:
        Dictionary of localized UI messages.

    Raises:
        ValueError: If `lang` is unsupported.

    Example:
        >>> msg = load_i18n_bundle("ur")
    """
    code = lang.strip().lower()
    if code not in {"en", "ur"}:
        raise ValueError(f"Unsupported i18n language code: {lang}")
    return load_yaml_config(I18N_DIR / f"{code}.yaml")
