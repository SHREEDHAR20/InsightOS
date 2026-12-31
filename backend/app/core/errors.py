"""Domain-level exceptions mapped to HTTP responses in ``main.py``."""
from __future__ import annotations


class InsightOSError(Exception):
    """Base class for handled application errors."""

    status_code = 400

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class NotFoundError(InsightOSError):
    status_code = 404


class PermissionDeniedError(InsightOSError):
    status_code = 403


class AuthError(InsightOSError):
    status_code = 401


class ValidationError(InsightOSError):
    status_code = 422


class ProcessingError(InsightOSError):
    status_code = 400
