from __future__ import annotations

import logging


def get_logger(name: str) -> logging.Logger:
    """Return a standard-library logger for ``name``.

    Args:
        name: Logger name, typically ``__name__``.

    Returns:
        A ``logging.Logger`` instance.
    """
    return logging.getLogger(name)
