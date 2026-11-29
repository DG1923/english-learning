"""#95 — local account value rules.

Normalization is applied on both registration and lookup so the unique
`username_norm` column is the single source of duplicate truth.
"""
from __future__ import annotations

import unicodedata

from english_learning_api.shared.exception.exceptions import ValidationException

LOCAL_ISSUER = "local"
MIN_USERNAME_LENGTH = 3
MAX_USERNAME_LENGTH = 64
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_BYTES = 128


def normalize_username(raw: str) -> str:
    """NFKC + casefold + strip; deterministic on every platform/Python."""
    return unicodedata.normalize("NFKC", raw).casefold().strip()


def validate_username(raw: str) -> str:
    if not isinstance(raw, str):
        raise ValidationException("username must be a string")
    username = normalize_username(raw)
    if not MIN_USERNAME_LENGTH <= len(username) <= MAX_USERNAME_LENGTH:
        raise ValidationException("username must be 3-64 characters")
    return username


def validate_password(raw: str) -> str:
    if not isinstance(raw, str):
        raise ValidationException("password must be a string")
    if not MIN_PASSWORD_LENGTH <= len(raw):
        raise ValidationException("password must be at least 12 characters")
    if len(raw.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValidationException("password must be at most 128 bytes")
    return raw
