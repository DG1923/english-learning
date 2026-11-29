from __future__ import annotations


class ApplicationError(Exception):
    """Base class for application-level errors raised by this service."""


class ValidationException(ApplicationError):
    """Raised when input fails validation."""


class DuplicateUsername(ApplicationError):
    """Raised when a normalized local username is already registered (#95)."""


class LocalAccountIntegrityError(ApplicationError):
    """A local-account DB integrity failure that is NOT a username duplicate (#95)."""


class NotFoundException(ApplicationError):
    """Raised when a requested resource cannot be found."""


class UnauthorizedException(ApplicationError):
    """Raised when a request is not authorized."""


class ConflictException(ApplicationError):
    """Raised when a request cannot be admitted right now (retryable)."""


class InfrastructureException(ApplicationError):
    """Raised when an infrastructure/backend call fails."""
