"""Shared frontend helpers for backend error handling, formatting, and data assembly."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
import streamlit as st

from backend.attendance import get_student_attendance
from backend.config import SUBJECT_MAX_MARKS, get_logger
from backend.exceptions import (
    DataStorageError,
    DuplicateRecordError,
    EduTrackError,
    RecordNotFoundError,
    ValidationError,
)
from backend.marks import get_student_marks
from backend.validation import MAX_REMARKS_LENGTH

logger = get_logger("frontend")

GENERAL_ATTENDANCE_LABEL = "General / Daily Roll Call"
CUSTOM_SUBJECT_LABEL = "Custom Subject..."

PAGES: tuple[str, ...] = (
    "Dashboard",
    "Student Management",
    "Attendance Management",
    "Marks Management",
    "Academic Analytics",
    "Reports & Exports",
)


def format_backend_error(exc: Exception) -> tuple[str, str]:
    """Convert a backend or runtime exception into ``(severity, user_message)``.

    Never exposes raw tracebacks to UI users; unexpected exceptions are logged.
    """
    if isinstance(exc, ValidationError):
        prefix = f"Invalid {exc.field}: " if exc.field else "Validation error: "
        return ("error", f"{prefix}{exc.message}")
    if isinstance(exc, DuplicateRecordError):
        return ("warning", exc.message)
    if isinstance(exc, RecordNotFoundError):
        return ("warning", exc.message)
    if isinstance(exc, DataStorageError):
        logger.error("Data storage failure in frontend: %s", exc.message)
        return ("error", f"Storage error: {exc.message}")
    if isinstance(exc, EduTrackError):
        logger.error("Backend error in frontend: %s", exc.message)
        return ("error", exc.message)

    logger.exception("Unexpected frontend runtime error", exc_info=exc)
    return (
        "error",
        "An unexpected error occurred while processing your request. "
        "Please verify your input or check application logs.",
    )


def display_backend_error(exc: Exception) -> None:
    """Display a formatted Streamlit warning or error message for ``exc``."""
    severity, message = format_backend_error(exc)
    if severity == "warning":
        st.warning(message)
    else:
        st.error(message)


def format_student_option(student: Mapping[str, Any]) -> str:
    """Format a student dictionary as a readable selectbox label."""
    return (
        f"{student['student_id']} — {student['full_name']} "
        f"({student['course']}, Sem {student['semester']}-{student['section']})"
    )


def get_subject_choices(*, include_general: bool = False, include_custom: bool = False) -> list[str]:
    """Return configured subject names with optional General and Custom choices."""
    choices: list[str] = []
    if include_general:
        choices.append(GENERAL_ATTENDANCE_LABEL)
    choices.extend(sorted(SUBJECT_MAX_MARKS.keys()))
    if include_custom:
        choices.append(CUSTOM_SUBJECT_LABEL)
    return choices


def format_attendance_remarks(subject: str | None, remarks: str) -> str:
    """Combine optional subject context and notes for backend daily attendance ``remarks``.

    Member 1's ``attendance.csv`` stores daily records keyed by ``(student_id, date)``
    with a ``remarks`` field (max 250 characters). When a subject is selected in the UI,
    this helper tags it cleanly inside ``remarks`` without altering the CSV schema.
    """
    cleaned_remarks = remarks.strip() if isinstance(remarks, str) else ""
    cleaned_subject = subject.strip() if isinstance(subject, str) else ""

    if not cleaned_subject or cleaned_subject == GENERAL_ATTENDANCE_LABEL:
        combined = cleaned_remarks
    elif cleaned_remarks:
        combined = f"[{cleaned_subject}] {cleaned_remarks}"
    else:
        combined = f"[{cleaned_subject}]"

    if len(combined) > MAX_REMARKS_LENGTH:
        combined = combined[: MAX_REMARKS_LENGTH - 3].rstrip() + "..."
    return combined


def collect_all_attendance_records(
    students: Sequence[Mapping[str, Any]],
    *,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Collect attendance history across all students through backend functions only."""
    rows: list[dict[str, Any]] = []
    for student in students:
        history = get_student_attendance(student["student_id"], data_dir=data_dir)
        for entry in history:
            rows.append(
                {
                    "student_id": entry["student_id"],
                    "full_name": student["full_name"],
                    "course": student["course"],
                    "semester": student["semester"],
                    "section": student["section"],
                    "date": entry["date"],
                    "status": entry["status"],
                    "remarks": entry["remarks"],
                }
            )
    rows.sort(key=lambda item: (item["date"], item["student_id"]), reverse=True)
    return rows


def collect_all_marks_records(
    students: Sequence[Mapping[str, Any]],
    *,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Collect subject-wise marks across all students through backend functions only."""
    rows: list[dict[str, Any]] = []
    for student in students:
        marks = get_student_marks(student["student_id"], data_dir=data_dir)
        for entry in marks:
            rows.append(
                {
                    "student_id": entry["student_id"],
                    "full_name": student["full_name"],
                    "course": student["course"],
                    "semester": entry["semester"],
                    "section": student["section"],
                    "subject": entry["subject"],
                    "marks_obtained": entry["marks_obtained"],
                    "max_marks": entry["max_marks"],
                    "percentage": entry["percentage"],
                    "grade": entry["grade"],
                    "status": "Pass" if entry["passed"] else "Fail",
                }
            )
    rows.sort(key=lambda item: (item["student_id"], item["semester"], item["subject"]))
    return rows


def build_attendance_marks_comparison(
    attendance_summary: Mapping[str, Any],
    semester_results: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Pair per-student attendance percentage with academic percentage for comparison charts."""
    att_by_id = {
        item["student_id"].upper(): item
        for item in attendance_summary.get("students", [])
    }
    paired: list[dict[str, Any]] = []
    for res in semester_results:
        if res.get("subject_count", 0) == 0:
            continue
        att = att_by_id.get(res["student_id"].upper())
        if not att or att.get("total_classes", 0) == 0:
            continue
        paired.append(
            {
                "student_id": res["student_id"],
                "full_name": res["full_name"],
                "course": res["course"],
                "semester": res["semester"],
                "section": res["section"],
                "attendance_percentage": float(att["attendance_percentage"]),
                "marks_percentage": float(res["percentage"]),
                "grade": res["grade"],
                "result_status": res["result_status"],
            }
        )
    return paired


def compute_descriptive_correlation(
    comparison_rows: Sequence[Mapping[str, Any]],
) -> float | None:
    """Return descriptive Pearson correlation between attendance % and marks % using NumPy.

    Returns ``None`` when fewer than 2 paired students exist or either series has zero variance.
    """
    if len(comparison_rows) < 2:
        return None
    att = np.array([row["attendance_percentage"] for row in comparison_rows], dtype=float)
    marks = np.array([row["marks_percentage"] for row in comparison_rows], dtype=float)
    if np.std(att) == 0.0 or np.std(marks) == 0.0:
        return None
    corr = float(np.corrcoef(att, marks)[0, 1])
    return round(corr, 3) if np.isfinite(corr) else None


def build_dataframe(
    rows: Sequence[Mapping[str, Any]],
    column_labels: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Convert backend list-of-dicts output into a clean display DataFrame."""
    if not rows:
        cols = list(column_labels.values()) if column_labels else []
        return pd.DataFrame(columns=cols)
    df = pd.DataFrame(list(rows))
    if column_labels:
        existing = [col for col in column_labels if col in df.columns]
        df = df[existing].rename(columns={col: column_labels[col] for col in existing})
    return df


def build_attendance_trend(
    attendance_records: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Aggregate real attendance records chronologically by date for trend visualization."""
    if not attendance_records:
        return []
    grouped: dict[str, dict[str, int]] = {}
    for rec in attendance_records:
        iso_date = str(rec["date"])
        bucket = grouped.setdefault(iso_date, {"present": 0, "total": 0})
        bucket["total"] += 1
        if rec["status"] == "Present":
            bucket["present"] += 1

    trend: list[dict[str, Any]] = []
    for iso_date in sorted(grouped.keys()):
        counts = grouped[iso_date]
        total = counts["total"]
        present = counts["present"]
        absent = total - present
        pct = round((present / total) * 100.0, 2) if total > 0 else 0.0
        trend.append(
            {
                "date": iso_date,
                "present": present,
                "absent": absent,
                "total": total,
                "attendance_percentage": pct,
            }
        )
    return trend


def build_recent_activity(
    students: Sequence[Mapping[str, Any]],
    attendance_records: Sequence[Mapping[str, Any]],
    *,
    limit: int = 8,
) -> list[dict[str, str]]:
    """Build a chronological feed strictly from persisted attendance and admission dates."""
    events: list[dict[str, str]] = []
    for rec in attendance_records:
        note = f" — {rec['remarks']}" if rec.get("remarks") else ""
        events.append(
            {
                "date": str(rec["date"]),
                "category": "Attendance",
                "tone": "success" if rec["status"] == "Present" else "danger",
                "summary": f"{rec['full_name']} ({rec['student_id']}) marked {rec['status']}{note}",
            }
        )
    for student in students:
        events.append(
            {
                "date": str(student["admission_date"]),
                "category": "Enrollment",
                "tone": "info",
                "summary": (
                    f"{student['full_name']} ({student['student_id']}) admitted to "
                    f"{student['course']} (Sem {student['semester']}-{student['section']})"
                ),
            }
        )
    events.sort(key=lambda item: (item["date"], item["summary"]), reverse=True)
    return events[: max(1, int(limit))]
