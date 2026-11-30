"""Centralized configuration for EduTrack file paths, CSV schemas, and academic rules."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Mapping

from backend.exceptions import ValidationError

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR: Path = BASE_DIR / "data"
SAMPLE_DATA_DIR: Path = BASE_DIR / "sample_data"

STUDENTS_FILENAME: str = "students.csv"
ATTENDANCE_FILENAME: str = "attendance.csv"
MARKS_FILENAME: str = "marks.csv"

STUDENT_COLUMNS: tuple[str, ...] = (
    "student_id",
    "full_name",
    "email",
    "phone_number",
    "course",
    "semester",
    "section",
    "admission_date",
)

STUDENT_DTYPES: dict[str, str] = {
    "student_id": "string",
    "full_name": "string",
    "email": "string",
    "phone_number": "string",
    "course": "string",
    "semester": "Int64",
    "section": "string",
    "admission_date": "string",
}

ATTENDANCE_COLUMNS: tuple[str, ...] = (
    "student_id",
    "date",
    "status",
    "remarks",
)

ATTENDANCE_DTYPES: dict[str, str] = {
    "student_id": "string",
    "date": "string",
    "status": "string",
    "remarks": "string",
}

MARKS_COLUMNS: tuple[str, ...] = (
    "student_id",
    "semester",
    "subject",
    "marks_obtained",
    "max_marks",
)

MARKS_DTYPES: dict[str, str] = {
    "student_id": "string",
    "semester": "Int64",
    "subject": "string",
    "marks_obtained": "float64",
    "max_marks": "float64",
}

MIN_SEMESTER: int = 1
MAX_SEMESTER: int = 12

DEFAULT_ATTENDANCE_THRESHOLD: float = 75.0
VALID_ATTENDANCE_STATUSES: tuple[str, ...] = ("Present", "Absent")

DEFAULT_MAX_MARKS: float = 100.0
PASS_PERCENTAGE: float = 40.0

# Subject-specific maximum marks (matched case-insensitively).
# Unlisted subjects fall back to DEFAULT_MAX_MARKS.
SUBJECT_MAX_MARKS: dict[str, float] = {
    "Mathematics": 100.0,
    "Python Programming": 100.0,
    "Data Structures": 100.0,
    "Database Management Systems": 100.0,
    "Computer Networks": 100.0,
    "Operating Systems": 100.0,
    "Software Engineering": 100.0,
    "Python Lab": 50.0,
    "DBMS Lab": 50.0,
    "Data Structures Lab": 50.0,
}

# Ordered descending as (minimum_inclusive_percentage, grade_label).
DEFAULT_GRADING_SCALE: tuple[tuple[float, str], ...] = (
    (90.0, "A+"),
    (80.0, "A"),
    (70.0, "B+"),
    (60.0, "B"),
    (50.0, "C"),
    (40.0, "D"),
    (0.0, "F"),
)

LOGGER_NAME: str = "edutrack"


def get_data_path(filename: str, data_dir: str | Path | None = None) -> Path:
    """Return the path to a CSV data file under ``data_dir`` (or ``DEFAULT_DATA_DIR``)."""
    if (
        not isinstance(filename, str)
        or not filename.strip()
        or filename in (".", "..")
        or Path(filename).name != filename
        or "/" in filename
        or "\\" in filename
    ):
        raise ValidationError(
            f"Invalid data filename '{filename}'. Provide a plain filename without path separators.",
            field="filename",
        )
    base = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR
    return base / filename


def find_configured_subject_max_marks(
    subject: str,
    subject_max_marks: Mapping[str, float] | None = None,
) -> float | None:
    """Return the configured max marks for ``subject`` if explicitly listed, else ``None``."""
    if not isinstance(subject, str) or not subject.strip():
        raise ValidationError("'subject' must be a non-empty string.", field="subject")
    mapping = subject_max_marks if subject_max_marks is not None else SUBJECT_MAX_MARKS
    normalized = subject.strip().lower()
    for name, limit in mapping.items():
        if name.strip().lower() == normalized:
            return float(limit)
    return None


def get_subject_max_marks(
    subject: str,
    subject_max_marks: Mapping[str, float] | None = None,
) -> float:
    """Return the configured maximum marks for ``subject`` (case-insensitive)."""
    configured = find_configured_subject_max_marks(subject, subject_max_marks=subject_max_marks)
    return configured if configured is not None else float(DEFAULT_MAX_MARKS)


def get_logger(name: str | None = None) -> logging.Logger:
    """Return an EduTrack logger without forcing console output during imports/tests."""
    root = logging.getLogger(LOGGER_NAME)
    if not root.handlers:
        root.addHandler(logging.NullHandler())
    if not name or name == LOGGER_NAME:
        return root
    return logging.getLogger(f"{LOGGER_NAME}.{name}")


def configure_logging(
    level: int = logging.INFO,
    log_file: str | Path | None = None,
) -> logging.Logger:
    """Attach console (and optional file) handlers to the EduTrack logger."""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if not any(type(h) is logging.StreamHandler for h in logger.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    if log_file is not None:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        resolved = str(log_path.resolve())
        if not any(
            isinstance(h, logging.FileHandler) and h.baseFilename == resolved
            for h in logger.handlers
        ):
            file_handler = logging.FileHandler(log_path, encoding="utf-8")
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

    return logger
