"""Module C: Subject-wise marks entry, updates, percentage, grading, and semester summaries."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

import pandas as pd

from backend.config import (
    DEFAULT_GRADING_SCALE,
    DEFAULT_MAX_MARKS,
    MARKS_COLUMNS,
    MARKS_DTYPES,
    MARKS_FILENAME,
    PASS_PERCENTAGE,
    find_configured_subject_max_marks,
    get_data_path,
    get_logger,
)
from backend.exceptions import (
    DataStorageError,
    DuplicateRecordError,
    RecordNotFoundError,
    ValidationError,
)
from backend.student import get_all_students, get_student_by_id
from backend.validation import (
    _is_bool,
    validate_marks,
    validate_percentage,
    validate_semester,
    validate_subject,
)
from utils.storage import append_rows, read_csv_safe, write_csv_safe

logger = get_logger("marks")

GradingScale = Sequence[tuple[float, str]]


def _marks_path(data_dir: str | Path | None = None) -> Path:
    return get_data_path(MARKS_FILENAME, data_dir=data_dir)


def load_marks_dataframe(data_dir: str | Path | None = None) -> pd.DataFrame:
    """Load ``marks.csv`` and enforce domain constraints on persisted score ranges."""
    df = read_csv_safe(
        _marks_path(data_dir),
        MARKS_COLUMNS,
        dtypes=MARKS_DTYPES,
        auto_create=True,
    )
    if not df.empty:
        if (df["max_marks"] <= 0).any():
            raise DataStorageError("Corrupted marks.csv: 'max_marks' must be greater than 0.")
        if (df["marks_obtained"] < 0).any() or (df["marks_obtained"] > df["max_marks"]).any():
            raise DataStorageError(
                "Corrupted marks.csv: 'marks_obtained' must be within [0, max_marks]."
            )
    return df


def _resolve_subject_max_marks(
    subject: str,
    max_marks: float | None,
    subject_max_marks: Mapping[str, float] | None,
    *,
    fallback_max: float | None = None,
) -> float:
    configured = find_configured_subject_max_marks(subject, subject_max_marks=subject_max_marks)
    if max_marks is None:
        if subject_max_marks is not None and configured is not None:
            return configured
        if fallback_max is not None:
            return fallback_max
        return configured if configured is not None else float(DEFAULT_MAX_MARKS)

    _, parsed_max = validate_marks(0.0, max_marks)
    if configured is not None and parsed_max != configured:
        raise ValidationError(
            f"'max_marks' ({parsed_max}) does not match configured maximum ({configured}) for '{subject}'.",
            field="max_marks",
        )
    return parsed_max


def _validate_grading_scale(grading_scale: GradingScale | None) -> list[tuple[float, str]]:
    scale = DEFAULT_GRADING_SCALE if grading_scale is None else grading_scale
    if not isinstance(scale, Sequence) or isinstance(scale, (str, bytes)) or len(scale) == 0:
        raise ValidationError(
            "Grading scale must be a non-empty sequence of (min_percentage, grade) pairs.",
            field="grading_scale",
        )

    cleaned: list[tuple[float, str]] = []
    for entry in scale:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise ValidationError(
                "Each grading scale entry must be a (min_percentage, grade) pair.",
                field="grading_scale",
            )
        min_pct = validate_percentage(entry[0], field="grading_scale")
        label = entry[1]
        if not isinstance(label, str) or not label.strip():
            raise ValidationError(
                "Each grade label in the grading scale must be a non-empty string.",
                field="grading_scale",
            )
        cleaned.append((min_pct, label.strip()))

    cleaned.sort(key=lambda pair: pair[0], reverse=True)
    return cleaned


def calculate_percentage(marks_obtained: float, max_marks: float) -> float:
    """Return ``(marks_obtained / max_marks) * 100`` rounded to 2 decimals (0.0 for 0/0)."""
    if (
        not _is_bool(marks_obtained)
        and not _is_bool(max_marks)
        and marks_obtained == 0
        and max_marks == 0
    ):
        return 0.0

    obtained, maximum = validate_marks(marks_obtained, max_marks)
    return round((obtained / maximum) * 100.0, 2)


def calculate_grade(
    percentage: float,
    *,
    grading_scale: GradingScale | None = None,
) -> str:
    """Map a percentage score (0-100) to a letter grade using a configurable scale.

    Default scale: A+ (>=90), A (>=80), B+ (>=70), B (>=60), C (>=50), D (>=40), F (<40).
    """
    pct = validate_percentage(percentage)
    scale = _validate_grading_scale(grading_scale)

    for min_threshold, grade_label in scale:
        if pct >= min_threshold:
            return grade_label
    return scale[-1][1]


def _row_to_marks_dict(
    row: pd.Series,
    *,
    grading_scale: GradingScale | None = None,
    pass_percentage: float = PASS_PERCENTAGE,
) -> dict[str, Any]:
    obtained = float(row["marks_obtained"])
    maximum = float(row["max_marks"])
    pct = calculate_percentage(obtained, maximum)
    return {
        "student_id": str(row["student_id"]),
        "semester": int(row["semester"]),
        "subject": str(row["subject"]),
        "marks_obtained": obtained,
        "max_marks": maximum,
        "percentage": pct,
        "grade": calculate_grade(pct, grading_scale=grading_scale),
        "passed": pct >= pass_percentage,
    }


def add_marks(
    student_id: str,
    subject: str,
    marks_obtained: float,
    *,
    semester: int | None = None,
    max_marks: float | None = None,
    subject_max_marks: Mapping[str, float] | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float = PASS_PERCENTAGE,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Add subject-wise marks for a registered student.

    Defaults ``semester`` to the student's current semester and validates marks
    against the subject's configured maximum from ``backend.config.SUBJECT_MAX_MARKS``.

    Raises:
        ValidationError: If student ID, subject, semester, or marks are invalid.
        RecordNotFoundError: If ``student_id`` is not registered.
        DuplicateRecordError: If marks already exist for ``(student_id, semester, subject)``.
        DataStorageError: If reading or writing CSV files fails.
    """
    student = get_student_by_id(student_id, data_dir=data_dir)
    canonical_id = student["student_id"]
    target_semester = validate_semester(semester) if semester is not None else student["semester"]
    cleaned_subject = validate_subject(subject)
    min_pass = validate_percentage(pass_percentage, field="pass_percentage")

    effective_max = _resolve_subject_max_marks(cleaned_subject, max_marks, subject_max_marks)
    obtained, maximum = validate_marks(marks_obtained, effective_max)

    row_payload = {
        "student_id": canonical_id,
        "semester": target_semester,
        "subject": cleaned_subject,
        "marks_obtained": obtained,
        "max_marks": maximum,
    }

    df = load_marks_dataframe(data_dir=data_dir)
    if not df.empty:
        dup_mask = (
            (df["student_id"].str.upper() == canonical_id.upper())
            & (df["semester"] == target_semester)
            & (df["subject"].str.lower() == cleaned_subject.lower())
        )
        if dup_mask.any():
            raise DuplicateRecordError(
                f"Marks for student '{canonical_id}', semester {target_semester}, "
                f"subject '{cleaned_subject}' already exist. Use update_marks() to modify."
            )

    updated_df = append_rows(df, [row_payload], MARKS_COLUMNS, MARKS_DTYPES)
    write_csv_safe(_marks_path(data_dir), updated_df, MARKS_COLUMNS)

    pct = calculate_percentage(obtained, maximum)
    logger.info(
        "Added marks student='%s' sem=%d subject='%s' score=%.2f/%.2f",
        canonical_id,
        target_semester,
        cleaned_subject,
        obtained,
        maximum,
    )
    return {
        **row_payload,
        "percentage": pct,
        "grade": calculate_grade(pct, grading_scale=grading_scale),
        "passed": pct >= min_pass,
    }


def update_marks(
    student_id: str,
    subject: str,
    marks_obtained: float,
    *,
    semester: int | None = None,
    max_marks: float | None = None,
    subject_max_marks: Mapping[str, float] | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float = PASS_PERCENTAGE,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Update an existing subject marks record.

    Preserves the entry's existing ``max_marks`` when ``max_marks`` and
    ``subject_max_marks`` are both omitted.

    Raises:
        ValidationError: If inputs or marks values are invalid.
        RecordNotFoundError: If the student or target subject entry does not exist.
        DataStorageError: If reading or writing CSV files fails.
    """
    student = get_student_by_id(student_id, data_dir=data_dir)
    canonical_id = student["student_id"]
    target_semester = validate_semester(semester) if semester is not None else student["semester"]
    cleaned_subject = validate_subject(subject)
    min_pass = validate_percentage(pass_percentage, field="pass_percentage")

    df = load_marks_dataframe(data_dir=data_dir)
    if df.empty:
        raise RecordNotFoundError(
            f"No marks found for student '{canonical_id}', semester {target_semester}, "
            f"subject '{cleaned_subject}'."
        )

    mask = (
        (df["student_id"].str.upper() == canonical_id.upper())
        & (df["semester"] == target_semester)
        & (df["subject"].str.lower() == cleaned_subject.lower())
    )
    matches = df.index[mask]
    if len(matches) == 0:
        raise RecordNotFoundError(
            f"No marks found for student '{canonical_id}', semester {target_semester}, "
            f"subject '{cleaned_subject}'."
        )

    idx = matches[0]
    effective_max = _resolve_subject_max_marks(
        cleaned_subject,
        max_marks,
        subject_max_marks,
        fallback_max=float(df.at[idx, "max_marks"]),
    )

    obtained, maximum = validate_marks(marks_obtained, effective_max)
    df.at[idx, "marks_obtained"] = obtained
    df.at[idx, "max_marks"] = maximum

    write_csv_safe(_marks_path(data_dir), df, MARKS_COLUMNS)
    updated_record = _row_to_marks_dict(
        df.loc[idx], grading_scale=grading_scale, pass_percentage=min_pass
    )
    logger.info(
        "Updated marks student='%s' sem=%d subject='%s' score=%.2f/%.2f",
        canonical_id,
        target_semester,
        updated_record["subject"],
        updated_record["marks_obtained"],
        updated_record["max_marks"],
    )
    return updated_record


def get_student_marks(
    student_id: str,
    *,
    semester: int | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float = PASS_PERCENTAGE,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return subject marks for a student, optionally filtered by semester."""
    student = get_student_by_id(student_id, data_dir=data_dir)
    target_semester = validate_semester(semester) if semester is not None else None
    min_pass = validate_percentage(pass_percentage, field="pass_percentage")

    df = load_marks_dataframe(data_dir=data_dir)
    if df.empty:
        return []

    filtered = df[df["student_id"].str.upper() == student["student_id"].upper()]
    if target_semester is not None:
        filtered = filtered[filtered["semester"] == target_semester]
    if filtered.empty:
        return []

    filtered = filtered.sort_values(by=["semester", "subject"], ascending=[True, True])
    return [
        _row_to_marks_dict(row, grading_scale=grading_scale, pass_percentage=min_pass)
        for _, row in filtered.iterrows()
    ]


def calculate_total_marks(
    student_id: str,
    *,
    semester: int | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Return total obtained marks, total maximum marks, and subject count for a student."""
    target_semester = validate_semester(semester) if semester is not None else None
    marks_list = get_student_marks(student_id, semester=target_semester, data_dir=data_dir)
    canonical_id = marks_list[0]["student_id"] if marks_list else get_student_by_id(student_id, data_dir=data_dir)["student_id"]
    return {
        "student_id": canonical_id,
        "semester": target_semester,
        "subject_count": len(marks_list),
        "total_marks_obtained": round(sum(item["marks_obtained"] for item in marks_list), 2),
        "total_max_marks": round(sum(item["max_marks"] for item in marks_list), 2),
    }


def calculate_student_percentage(
    student_id: str,
    *,
    semester: int | None = None,
    data_dir: str | Path | None = None,
) -> float:
    """Return overall percentage for a student (or ``0.0`` if no marks exist)."""
    totals = calculate_total_marks(student_id, semester=semester, data_dir=data_dir)
    if totals["total_max_marks"] == 0:
        return 0.0
    return calculate_percentage(totals["total_marks_obtained"], totals["total_max_marks"])


def _build_semester_summary(
    student: Mapping[str, Any],
    target_semester: int,
    marks_df: pd.DataFrame,
    *,
    grading_scale: GradingScale | None,
    min_pass: float,
) -> dict[str, Any]:
    if marks_df.empty:
        subjects: list[dict[str, Any]] = []
    else:
        filtered = marks_df[
            (marks_df["student_id"].str.upper() == student["student_id"].upper())
            & (marks_df["semester"] == target_semester)
        ].sort_values(by="subject", ascending=True)
        subjects = [
            _row_to_marks_dict(row, grading_scale=grading_scale, pass_percentage=min_pass)
            for _, row in filtered.iterrows()
        ]

    total_obtained = round(sum(s["marks_obtained"] for s in subjects), 2)
    total_max = round(sum(s["max_marks"] for s in subjects), 2)
    overall_pct = calculate_percentage(total_obtained, total_max) if total_max > 0 else 0.0
    overall_grade = (
        calculate_grade(overall_pct, grading_scale=grading_scale) if subjects else "N/A"
    )

    passed_subjects = [s["subject"] for s in subjects if s["passed"]]
    failed_subjects = [s["subject"] for s in subjects if not s["passed"]]

    if not subjects:
        result_status = "No Marks Recorded"
        highest_subject = None
        lowest_subject = None
    else:
        result_status = "Pass" if (not failed_subjects and overall_pct >= min_pass) else "Fail"
        best = max(subjects, key=lambda s: s["percentage"])
        worst = min(subjects, key=lambda s: s["percentage"])
        highest_subject = {
            "subject": best["subject"],
            "marks_obtained": best["marks_obtained"],
            "max_marks": best["max_marks"],
            "percentage": best["percentage"],
        }
        lowest_subject = {
            "subject": worst["subject"],
            "marks_obtained": worst["marks_obtained"],
            "max_marks": worst["max_marks"],
            "percentage": worst["percentage"],
        }

    return {
        "student_id": student["student_id"],
        "full_name": student["full_name"],
        "course": student["course"],
        "semester": target_semester,
        "section": student["section"],
        "subject_count": len(subjects),
        "subjects": subjects,
        "total_marks_obtained": total_obtained,
        "total_max_marks": total_max,
        "percentage": overall_pct,
        "grade": overall_grade,
        "pass_percentage": min_pass,
        "passed_subjects": passed_subjects,
        "failed_subjects": failed_subjects,
        "result_status": result_status,
        "highest_subject": highest_subject,
        "lowest_subject": lowest_subject,
    }


def get_semester_result_summary(
    student_id: str,
    *,
    semester: int | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Generate a semester result summary for a single student."""
    student = get_student_by_id(student_id, data_dir=data_dir)
    target_semester = validate_semester(semester) if semester is not None else student["semester"]
    min_pass = (
        validate_percentage(pass_percentage, field="pass_percentage")
        if pass_percentage is not None
        else float(PASS_PERCENTAGE)
    )
    marks_df = load_marks_dataframe(data_dir=data_dir)
    return _build_semester_summary(
        student,
        target_semester,
        marks_df,
        grading_scale=grading_scale,
        min_pass=min_pass,
    )


def get_all_semester_results(
    *,
    semester: int | None = None,
    course: str | None = None,
    section: str | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Generate semester result summaries for all matching students, sorted by percentage descending."""
    min_pass = (
        validate_percentage(pass_percentage, field="pass_percentage")
        if pass_percentage is not None
        else float(PASS_PERCENTAGE)
    )
    target_sem_filter = validate_semester(semester) if semester is not None else None
    students = get_all_students(
        course=course,
        semester=target_sem_filter,
        section=section,
        sort_by="student_id",
        data_dir=data_dir,
    )
    marks_df = load_marks_dataframe(data_dir=data_dir)

    results = [
        _build_semester_summary(
            student,
            target_sem_filter if target_sem_filter is not None else student["semester"],
            marks_df,
            grading_scale=grading_scale,
            min_pass=min_pass,
        )
        for student in students
    ]
    results.sort(key=lambda r: (-r["percentage"], r["student_id"]))
    return results
