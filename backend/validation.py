"""Input validation and normalization helpers using regular expressions."""

from __future__ import annotations

import math
import numbers
import re
from datetime import date, datetime
from typing import Any, Mapping

from backend.config import (
    MAX_SEMESTER,
    MIN_SEMESTER,
    STUDENT_COLUMNS,
    VALID_ATTENDANCE_STATUSES,
)
from backend.exceptions import ValidationError

STUDENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{2,19}$")
FULL_NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z\s.'-]{1,99}$")
EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9._%+-]{0,62}[A-Za-z0-9])?"
    r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*"
    r"\.[A-Za-z]{2,}$"
)
PHONE_PATTERN = re.compile(
    r"^\+?(?:(?:\([0-9]{1,5}\)[\s\-]?)[0-9]+|[0-9]+)(?:[\s\-](?:\([0-9]{1,5}\)|[0-9]+))*$"
)
COURSE_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\s.&/()-]{1,99}$")
SECTION_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,9}$")
SUBJECT_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\s.&/+:#()-]{1,99}$")
ISO_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_MULTI_SPACE = re.compile(r"\s+")
_NON_DIGIT = re.compile(r"\D")
_REPEATED_NAME_PUNCT = re.compile(r"[.'-]{2,}")
_UNSAFE_REMARKS_PREFIXES = ("=", "@", "\t", "\r")
MAX_REMARKS_LENGTH = 250


def _is_bool(value: Any) -> bool:
    return isinstance(value, bool) or (
        type(value).__module__ == "numpy" and type(value).__name__ == "bool_"
    )


def _require_non_empty_string(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"'{field}' must be a non-empty string.", field=field)
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(f"'{field}' cannot be empty.", field=field)
    return cleaned


def validate_student_id(student_id: Any) -> str:
    """Validate a 3-20 character student ID (letters, digits, hyphens, underscores)."""
    cleaned = _require_non_empty_string(student_id, "student_id")
    if not STUDENT_ID_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            "Invalid student ID. Use 3-20 alphanumeric characters (hyphens and underscores allowed).",
            field="student_id",
        )
    return cleaned


def validate_full_name(full_name: Any) -> str:
    """Validate and normalize spacing in a student's full name."""
    cleaned = _MULTI_SPACE.sub(" ", _require_non_empty_string(full_name, "full_name"))
    alpha_count = sum(ch.isalpha() for ch in cleaned)
    if (
        not FULL_NAME_PATTERN.fullmatch(cleaned)
        or alpha_count < 2
        or _REPEATED_NAME_PUNCT.search(cleaned)
        or cleaned.endswith(("-", "'"))
    ):
        raise ValidationError(
            "Invalid full name. Use 2-100 alphabetic characters (spaces, '.', \"'\", '-' allowed).",
            field="full_name",
        )
    return cleaned


def validate_email(email: Any) -> str:
    """Validate and lowercase an email address."""
    cleaned = _require_non_empty_string(email, "email").lower()
    local_part = cleaned.split("@", 1)[0] if "@" in cleaned else ""
    if ".." in local_part or not EMAIL_PATTERN.fullmatch(cleaned):
        raise ValidationError(f"Invalid email address: '{cleaned}'.", field="email")
    return cleaned


def validate_phone_number(phone_number: Any) -> str:
    """Validate a phone number string containing 10-15 digits."""
    cleaned = _require_non_empty_string(phone_number, "phone_number")
    if len(cleaned) > 25 or not PHONE_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            "Invalid phone number format. Provide 10-15 digits (optional '+', spaces, hyphens, or parentheses).",
            field="phone_number",
        )
    digits = _NON_DIGIT.sub("", cleaned)
    if not (10 <= len(digits) <= 15):
        raise ValidationError(
            "Phone number must contain between 10 and 15 digits.",
            field="phone_number",
        )
    return cleaned


def validate_course(course: Any) -> str:
    """Validate and normalize a course name."""
    cleaned = _MULTI_SPACE.sub(" ", _require_non_empty_string(course, "course"))
    if not COURSE_PATTERN.fullmatch(cleaned):
        raise ValidationError("Invalid course name.", field="course")
    return cleaned


def validate_semester(semester: Any) -> int:
    """Validate a semester integer within ``[MIN_SEMESTER, MAX_SEMESTER]``."""
    if _is_bool(semester) or semester is None:
        raise ValidationError(
            f"Semester must be an integer between {MIN_SEMESTER} and {MAX_SEMESTER}.",
            field="semester",
        )
    if isinstance(semester, numbers.Integral):
        parsed = int(semester)
    elif isinstance(semester, str) and re.fullmatch(r"\s*[+-]?\d+\s*", semester):
        parsed = int(semester.strip())
    else:
        raise ValidationError(
            f"Semester must be an integer between {MIN_SEMESTER} and {MAX_SEMESTER}.",
            field="semester",
        )

    if not (MIN_SEMESTER <= parsed <= MAX_SEMESTER):
        raise ValidationError(
            f"Semester must be between {MIN_SEMESTER} and {MAX_SEMESTER}; got {parsed}.",
            field="semester",
        )
    return parsed


def validate_section(section: Any) -> str:
    """Validate and uppercase a section code (e.g. 'A', 'B1')."""
    cleaned = _require_non_empty_string(section, "section").upper()
    if not SECTION_PATTERN.fullmatch(cleaned):
        raise ValidationError("Invalid section code.", field="section")
    return cleaned


def validate_date(date_value: Any, *, field: str = "date") -> str:
    """Validate a date (ISO string or date/datetime) and return ``YYYY-MM-DD``."""
    if isinstance(date_value, datetime):
        return date_value.date().isoformat()
    if isinstance(date_value, date):
        return date_value.isoformat()

    cleaned = _require_non_empty_string(date_value, field)
    if not ISO_DATE_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            f"Invalid {field} '{cleaned}'. Expected format YYYY-MM-DD.",
            field=field,
        )
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError(f"Invalid calendar date for {field}: '{cleaned}'.", field=field) from exc
    return parsed.isoformat()


def validate_attendance_status(status: Any) -> str:
    """Validate and normalize an attendance status ('Present' or 'Absent')."""
    cleaned = _require_non_empty_string(status, "status").lower()
    allowed = {valid.lower(): valid for valid in VALID_ATTENDANCE_STATUSES}
    if cleaned not in allowed:
        raise ValidationError(
            f"Invalid attendance status '{status}'. Must be one of: {', '.join(VALID_ATTENDANCE_STATUSES)}.",
            field="status",
        )
    return allowed[cleaned]


def validate_remarks(remarks: Any) -> str:
    """Validate optional attendance remarks (up to 250 characters, no formula prefixes)."""
    if remarks is None:
        return ""
    if not isinstance(remarks, str):
        raise ValidationError("'remarks' must be a string.", field="remarks")
    if remarks.startswith(("\t", "\r")):
        raise ValidationError("'remarks' cannot start with control characters.", field="remarks")
    cleaned = _MULTI_SPACE.sub(" ", remarks.strip())
    if cleaned.startswith(_UNSAFE_REMARKS_PREFIXES):
        raise ValidationError(
            "'remarks' cannot start with spreadsheet formula characters ('=' or '@').",
            field="remarks",
        )
    if len(cleaned) > MAX_REMARKS_LENGTH:
        raise ValidationError(
            f"'remarks' cannot exceed {MAX_REMARKS_LENGTH} characters.",
            field="remarks",
        )
    return cleaned


def validate_subject(subject: Any) -> str:
    """Validate and normalize a subject name."""
    cleaned = _MULTI_SPACE.sub(" ", _require_non_empty_string(subject, "subject"))
    if not SUBJECT_PATTERN.fullmatch(cleaned):
        raise ValidationError("Invalid subject name.", field="subject")
    return cleaned


def _parse_finite_float(value: Any, field: str) -> float:
    if _is_bool(value) or value is None:
        raise ValidationError(f"'{field}' must be a valid number.", field=field)
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"'{field}' must be a valid number.", field=field) from exc
    if not math.isfinite(parsed):
        raise ValidationError(f"'{field}' must be a finite number.", field=field)
    return parsed


def validate_marks(marks_obtained: Any, max_marks: Any) -> tuple[float, float]:
    """Validate ``marks_obtained`` against ``max_marks`` (0 <= marks <= max_marks, max_marks > 0)."""
    parsed_max = _parse_finite_float(max_marks, "max_marks")
    if parsed_max <= 0:
        raise ValidationError("'max_marks' must be greater than 0.", field="max_marks")

    parsed_marks = _parse_finite_float(marks_obtained, "marks_obtained")
    if parsed_marks < 0:
        raise ValidationError("'marks_obtained' cannot be negative.", field="marks_obtained")
    if parsed_marks > parsed_max:
        raise ValidationError(
            f"'marks_obtained' ({parsed_marks}) cannot exceed 'max_marks' ({parsed_max}).",
            field="marks_obtained",
        )
    return parsed_marks, parsed_max


def validate_percentage(percentage: Any, *, field: str = "percentage") -> float:
    """Validate a percentage value within ``[0.0, 100.0]``."""
    parsed = _parse_finite_float(percentage, field)
    if not (0.0 <= parsed <= 100.0):
        raise ValidationError(f"'{field}' must be between 0 and 100; got {parsed}.", field=field)
    return parsed


def validate_threshold(threshold: Any) -> float:
    """Validate an attendance percentage threshold within ``[0.0, 100.0]``."""
    return validate_percentage(threshold, field="threshold")


_STUDENT_FIELD_VALIDATORS = {
    "student_id": validate_student_id,
    "full_name": validate_full_name,
    "email": validate_email,
    "phone_number": validate_phone_number,
    "course": validate_course,
    "semester": validate_semester,
    "section": validate_section,
    "admission_date": lambda value: validate_date(value, field="admission_date"),
}


def validate_student_payload(
    student_data: Mapping[str, Any],
    *,
    partial: bool = False,
) -> dict[str, Any]:
    """Validate a student record dictionary for creation (full) or update (partial)."""
    if not isinstance(student_data, Mapping):
        raise ValidationError("Student data must be provided as a dictionary.")

    unknown_keys = sorted(set(student_data.keys()) - set(STUDENT_COLUMNS))
    if unknown_keys:
        raise ValidationError(f"Unknown student field(s): {', '.join(unknown_keys)}.")

    if partial:
        if not student_data:
            raise ValidationError("At least one field must be provided for update.")
        if "student_id" in student_data:
            raise ValidationError(
                "'student_id' cannot be modified after registration.",
                field="student_id",
            )
        fields_to_validate = list(student_data.keys())
    else:
        missing_fields = [col for col in STUDENT_COLUMNS if col not in student_data]
        if missing_fields:
            raise ValidationError(
                f"Missing required student field(s): {', '.join(missing_fields)}.",
                field=missing_fields[0],
            )
        fields_to_validate = list(STUDENT_COLUMNS)

    return {key: _STUDENT_FIELD_VALIDATORS[key](student_data[key]) for key in fields_to_validate}
