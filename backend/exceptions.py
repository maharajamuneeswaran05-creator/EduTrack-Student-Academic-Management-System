"""Custom exceptions raised by EduTrack backend modules."""

from __future__ import annotations


class EduTrackError(Exception):
    """Base exception for all EduTrack backend errors."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ValidationError(EduTrackError):
    """Raised when input data fails format, range, or business-rule checks."""

    def __init__(self, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.field = field


class DuplicateRecordError(EduTrackError):
    """Raised when creating a record that violates a uniqueness constraint."""


class RecordNotFoundError(EduTrackError):
    """Raised when a student, attendance, or marks record cannot be found."""


class DataStorageError(EduTrackError):
    """Raised when reading, validating, or writing a CSV file fails."""
