"""Privacy-safe structured logging helper (§4 & Operating Rule #10).

Purpose:
    Configures deterministic console logging and strips direct PII before emitting events.
Why:
    Enforces L7 aspect-oriented privacy and §6 P10 zero-PII log rules.
"""

import logging
from typing import Any, Dict

from src.audit.privacy_aspect import redact_pii_dict


def get_cdss_logger(name: str = "cdss", level: int = logging.INFO) -> logging.Logger:
    """Return a formatted non-duplicating Python logger instance.

    Purpose:
        Standardizes log formatting across CLI, training, and API verification scripts.
    Why:
        Supports §4 `logging_utils.py` while avoiding handler duplication.

    Args:
        name: Logger name.
        level: Standard `logging` severity threshold.

    Returns:
        Configured `logging.Logger`.

    Raises:
        None.

    Example:
        >>> logger = get_cdss_logger("cdss.test")
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
        logger.addHandler(handler)
    return logger


def log_safe_event(logger: logging.Logger, message: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Redact direct PII fields from payload before logging an operational event.

    Purpose:
        Guarantees patient identifiers (`name`, `cnic`, `phone`, `dob`) never enter runtime logs.
    Why:
        Traces to L7 privacy-by-aspect (Nazar 2026) and Operating Rule #10.

    Args:
        logger: Configured logger instance.
        message: Human-readable event summary.
        payload: Event telemetry mapping potentially holding PII keys.

    Returns:
        Redacted dictionary emitted safely alongside the log line.

    Raises:
        None.

    Example:
        >>> clean = log_safe_event(get_cdss_logger(), "intake", {"age": 55, "name": "Alice"})
    """
    safe = redact_pii_dict(payload)
    logger.info("%s | telemetry=%s", message, safe)
    return safe
