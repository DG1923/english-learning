from __future__ import annotations


class DbError(Exception):
    """Base error for the db lib."""


class DbConnectionError(DbError):
    """Raised when the database connection cannot be established."""


class DbQueryError(DbError):
    """Raised when a database query fails."""