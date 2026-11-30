"""Module A: Student registration, retrieval, search, update, and deletion."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from backend.config import (
    ATTENDANCE_COLUMNS,
    ATTENDANCE_DTYPES,
    ATTENDANCE_FILENAME,
    MARKS_COLUMNS,
    MARKS_DTYPES,
    MARKS_FILENAME,
    STUDENT_COLUMNS,
    STUDENT_DTYPES,
    STUDENTS_FILENAME,
    get_data_path,
    get_logger,
)
from backend.exceptions import (
    DuplicateRecordError,
    RecordNotFoundError,
    ValidationError,
)
from backend.validation import (
    validate_course,
    validate_section,
    validate_semester,
    validate_student_id,
    validate_student_payload,
)
from utils.storage import append_rows, read_csv_safe, write_csv_safe

logger = get_logger("student")


def _students_path(data_dir: str | Path | None = None) -> Path:
    return get_data_path(STUDENTS_FILENAME, data_dir=data_dir)


def _load_students_df(data_dir: str | Path | None = None) -> pd.DataFrame:
    return read_csv_safe(
        _students_path(data_dir),
        STUDENT_COLUMNS,
        dtypes=STUDENT_DTYPES,
        auto_create=True,
    )


def _row_to_student_dict(row: pd.Series) -> dict[str, Any]:
    return {
        "student_id": str(row["student_id"]),
        "full_name": str(row["full_name"]),
        "email": str(row["email"]),
        "phone_number": str(row["phone_number"]),
        "course": str(row["course"]),
        "semester": int(row["semester"]),
        "section": str(row["section"]),
        "admission_date": str(row["admission_date"]),
    }


def _find_student_index(df: pd.DataFrame, student_id: str) -> pd.Index:
    if df.empty:
        return pd.Index([])
    return df.index[df["student_id"].str.upper() == student_id.upper()]


def student_exists(student_id: str, *, data_dir: str | Path | None = None) -> bool:
    """Return ``True`` if ``student_id`` exists in ``students.csv``."""
    cleaned_id = validate_student_id(student_id)
    df = _load_students_df(data_dir=data_dir)
    return len(_find_student_index(df, cleaned_id)) > 0


def add_student(
    student_data: Mapping[str, Any] | None = None,
    *,
    student_id: str | None = None,
    full_name: str | None = None,
    email: str | None = None,
    phone_number: str | None = None,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    admission_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Register a new student after validating fields and uniqueness.

    Accepts either a ``student_data`` dictionary or explicit keyword arguments.

    Returns:
        Dictionary of the created student record.

    Raises:
        ValidationError: If required fields are missing or invalid.
        DuplicateRecordError: If ``student_id`` or ``email`` is already registered.
        DataStorageError: If reading or writing ``students.csv`` fails.
    """
    kwarg_fields = {
        "student_id": student_id,
        "full_name": full_name,
        "email": email,
        "phone_number": phone_number,
        "course": course,
        "semester": semester,
        "section": section,
        "admission_date": admission_date,
    }
    provided_kwargs = {key: val for key, val in kwarg_fields.items() if val is not None}

    if student_data is not None and provided_kwargs:
        raise ValidationError(
            "Pass either 'student_data' dictionary or individual keyword arguments, not both."
        )

    payload = student_data if student_data is not None else provided_kwargs
    validated = validate_student_payload(payload, partial=False)

    df = _load_students_df(data_dir=data_dir)
    if not df.empty:
        if (df["student_id"].str.upper() == validated["student_id"].upper()).any():
            raise DuplicateRecordError(
                f"Student with ID '{validated['student_id']}' already exists."
            )
        if (df["email"].str.lower() == validated["email"].lower()).any():
            raise DuplicateRecordError(
                f"A student with email '{validated['email']}' is already registered."
            )

    updated_df = append_rows(df, [validated], STUDENT_COLUMNS, STUDENT_DTYPES)
    write_csv_safe(_students_path(data_dir), updated_df, STUDENT_COLUMNS)
    logger.info("Registered student '%s' (%s)", validated["student_id"], validated["full_name"])
    return dict(validated)


def get_all_students(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    sort_by: str | None = "student_id",
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return all registered students, with optional course/semester/section filters.

    Raises:
        ValidationError: If any filter value or ``sort_by`` column is invalid.
        DataStorageError: If reading ``students.csv`` fails.
    """
    if sort_by is not None and sort_by not in STUDENT_COLUMNS:
        raise ValidationError(
            f"Invalid sort column '{sort_by}'. Must be one of {list(STUDENT_COLUMNS)}.",
            field="sort_by",
        )

    df = _load_students_df(data_dir=data_dir)

    if course is not None:
        cleaned_course = validate_course(course)
        if not df.empty:
            df = df[df["course"].str.lower() == cleaned_course.lower()]

    if semester is not None:
        cleaned_semester = validate_semester(semester)
        if not df.empty:
            df = df[df["semester"] == cleaned_semester]

    if section is not None:
        cleaned_section = validate_section(section)
        if not df.empty:
            df = df[df["section"].str.upper() == cleaned_section.upper()]

    if df.empty:
        return []

    if sort_by is not None:
        df = df.sort_values(by=sort_by, ascending=True, kind="mergesort")

    return [_row_to_student_dict(row) for _, row in df.iterrows()]


def get_student_by_id(
    student_id: str,
    *,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Return a single student dictionary by student ID (case-insensitive).

    Raises:
        ValidationError: If ``student_id`` fails format validation.
        RecordNotFoundError: If no matching student exists.
        DataStorageError: If reading ``students.csv`` fails.
    """
    cleaned_id = validate_student_id(student_id)
    df = _load_students_df(data_dir=data_dir)
    matches = _find_student_index(df, cleaned_id)
    if len(matches) == 0:
        raise RecordNotFoundError(f"Student with ID '{cleaned_id}' was not found.")
    return _row_to_student_dict(df.loc[matches[0]])


def search_students(
    query: str,
    *,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Search students by case-insensitive substring match on ``student_id`` or ``full_name``.

    Returns an empty list when ``query`` is blank whitespace.

    Raises:
        ValidationError: If ``query`` is not a string.
        DataStorageError: If reading ``students.csv`` fails.
    """
    if not isinstance(query, str):
        raise ValidationError("'query' must be a string.", field="query")

    cleaned = query.strip()
    if not cleaned:
        return []

    df = _load_students_df(data_dir=data_dir)
    if df.empty:
        return []

    id_match = df["student_id"].str.contains(cleaned, case=False, regex=False, na=False)
    name_match = df["full_name"].str.contains(cleaned, case=False, regex=False, na=False)
    filtered = df[id_match | name_match].sort_values(by="student_id", ascending=True)
    return [_row_to_student_dict(row) for _, row in filtered.iterrows()]


def update_student(
    student_id: str,
    updates: Mapping[str, Any],
    *,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Update one or more fields of an existing student (``student_id`` is immutable).

    Returns:
        Dictionary of the updated student record.

    Raises:
        ValidationError: If ``student_id`` or any update field is invalid.
        RecordNotFoundError: If the student does not exist.
        DuplicateRecordError: If the updated ``email`` belongs to another student.
        DataStorageError: If reading or writing ``students.csv`` fails.
    """
    cleaned_id = validate_student_id(student_id)
    validated_updates = validate_student_payload(updates, partial=True)

    df = _load_students_df(data_dir=data_dir)
    matches = _find_student_index(df, cleaned_id)
    if len(matches) == 0:
        raise RecordNotFoundError(f"Student with ID '{cleaned_id}' was not found.")
    idx = matches[0]

    if "email" in validated_updates:
        other_rows = df.drop(index=idx)
        if (
            not other_rows.empty
            and (other_rows["email"].str.lower() == validated_updates["email"].lower()).any()
        ):
            raise DuplicateRecordError(
                f"Another student is already registered with email '{validated_updates['email']}'."
            )

    for field, value in validated_updates.items():
        df.at[idx, field] = value

    write_csv_safe(_students_path(data_dir), df, STUDENT_COLUMNS)
    updated_record = _row_to_student_dict(df.loc[idx])
    logger.info("Updated student '%s' fields=%s", updated_record["student_id"], list(validated_updates))
    return updated_record


def _prepare_cascade_removal(
    filepath: Path,
    columns: tuple[str, ...],
    dtypes: dict[str, str],
    student_id_upper: str,
) -> tuple[Path, tuple[str, ...], pd.DataFrame] | None:
    """Pre-read and filter a linked CSV before writing anything, preventing orphaned state on corruption."""
    if not filepath.exists():
        return None
    df = read_csv_safe(filepath, columns, dtypes=dtypes, auto_create=False)
    if df.empty:
        return None
    remaining = df[df["student_id"].str.upper() != student_id_upper].reset_index(drop=True)
    if len(remaining) == len(df):
        return None
    return filepath, columns, remaining


def delete_student(
    student_id: str,
    *,
    cascade: bool = True,
    data_dir: str | Path | None = None,
) -> bool:
    """Delete a student record and optionally remove linked attendance and marks rows.

    Pre-validates linked CSV files before writing ``students.csv`` so a corrupted
    attendance or marks file cannot leave orphaned records behind.

    Returns:
        ``True`` after deletion succeeds.

    Raises:
        ValidationError: If ``student_id`` fails format validation.
        RecordNotFoundError: If no student matches ``student_id``.
        DataStorageError: If reading or writing CSV files fails.
    """
    cleaned_id = validate_student_id(student_id)
    df = _load_students_df(data_dir=data_dir)
    matches = _find_student_index(df, cleaned_id)
    if len(matches) == 0:
        raise RecordNotFoundError(f"Student with ID '{cleaned_id}' was not found.")

    canonical_id = str(df.loc[matches[0], "student_id"])
    remaining = df.drop(index=matches).reset_index(drop=True)

    pending_cascade_writes: list[tuple[Path, tuple[str, ...], pd.DataFrame]] = []
    if cascade:
        target_upper = canonical_id.upper()
        for fname, cols, dtypes in (
            (ATTENDANCE_FILENAME, ATTENDANCE_COLUMNS, ATTENDANCE_DTYPES),
            (MARKS_FILENAME, MARKS_COLUMNS, MARKS_DTYPES),
        ):
            prepared = _prepare_cascade_removal(
                get_data_path(fname, data_dir=data_dir),
                cols,
                dtypes,
                target_upper,
            )
            if prepared is not None:
                pending_cascade_writes.append(prepared)

    write_csv_safe(_students_path(data_dir), remaining, STUDENT_COLUMNS)
    for filepath, cols, filtered_df in pending_cascade_writes:
        write_csv_safe(filepath, filtered_df, cols)

    logger.info("Deleted student '%s' (cascade=%s)", canonical_id, cascade)
    return True
