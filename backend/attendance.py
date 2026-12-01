"""Module B: Daily attendance recording, querying, percentage, and shortage tracking.

Formula: Attendance Percentage = (Present Classes / Total Classes) * 100.
Returns 0.0 when Total Classes is 0.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

from backend.config import (
    ATTENDANCE_COLUMNS,
    ATTENDANCE_DTYPES,
    ATTENDANCE_FILENAME,
    DEFAULT_ATTENDANCE_THRESHOLD,
    get_data_path,
    get_logger,
)
from backend.exceptions import (
    DuplicateRecordError,
    RecordNotFoundError,
    ValidationError,
)
from backend.student import get_all_students, get_student_by_id
from backend.validation import (
    validate_attendance_status,
    validate_date,
    validate_remarks,
    validate_student_id,
    validate_threshold,
)
from utils.storage import append_rows, read_csv_safe, write_csv_safe

logger = get_logger("attendance")


def _attendance_path(data_dir: str | Path | None = None) -> Path:
    return get_data_path(ATTENDANCE_FILENAME, data_dir=data_dir)


def _load_attendance_df(data_dir: str | Path | None = None) -> pd.DataFrame:
    return read_csv_safe(
        _attendance_path(data_dir),
        ATTENDANCE_COLUMNS,
        dtypes=ATTENDANCE_DTYPES,
        auto_create=True,
    )


def _row_to_attendance_dict(row: pd.Series) -> dict[str, Any]:
    remarks = "" if pd.isna(row["remarks"]) else str(row["remarks"])
    return {
        "student_id": str(row["student_id"]),
        "date": str(row["date"]),
        "status": str(row["status"]),
        "remarks": remarks,
    }


def _filter_date_range(
    df: pd.DataFrame,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
) -> pd.DataFrame:
    start_iso = validate_date(start_date, field="start_date") if start_date is not None else None
    end_iso = validate_date(end_date, field="end_date") if end_date is not None else None

    if start_iso and end_iso and start_iso > end_iso:
        raise ValidationError(
            f"'start_date' ({start_iso}) cannot be after 'end_date' ({end_iso}).",
            field="start_date",
        )
    if df.empty:
        return df

    filtered = df
    if start_iso is not None:
        filtered = filtered[filtered["date"] >= start_iso]
    if end_iso is not None:
        filtered = filtered[filtered["date"] <= end_iso]
    return filtered


def _student_attendance_stats(
    student: Mapping[str, Any],
    df: pd.DataFrame,
    threshold: float,
) -> dict[str, Any]:
    """Compute attendance counts, percentage, and shortage flag for one student."""
    if df.empty:
        total_classes = 0
        present_classes = 0
    else:
        student_rows = df[df["student_id"].str.upper() == student["student_id"].upper()]
        total_classes = int(len(student_rows))
        present_classes = int((student_rows["status"] == "Present").sum())

    absent_classes = total_classes - present_classes
    percentage = round((present_classes / total_classes) * 100.0, 2) if total_classes > 0 else 0.0
    below_threshold = total_classes > 0 and percentage < threshold

    return {
        "student_id": student["student_id"],
        "full_name": student["full_name"],
        "course": student["course"],
        "semester": student["semester"],
        "section": student["section"],
        "total_classes": total_classes,
        "present_classes": present_classes,
        "absent_classes": absent_classes,
        "attendance_percentage": percentage,
        "threshold": threshold,
        "below_threshold": below_threshold,
    }


def record_attendance(
    student_id: str,
    attendance_date: str | date,
    status: str,
    *,
    remarks: str = "",
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Record daily attendance for a registered student.

    Returns:
        Dictionary of the created attendance record.

    Raises:
        ValidationError: If any input is invalid.
        RecordNotFoundError: If ``student_id`` is not registered.
        DuplicateRecordError: If attendance already exists for ``(student_id, date)``.
        DataStorageError: If reading or writing CSV files fails.
    """
    student = get_student_by_id(student_id, data_dir=data_dir)
    canonical_id = student["student_id"]
    iso_date = validate_date(attendance_date, field="date")
    normalized_status = validate_attendance_status(status)
    cleaned_remarks = validate_remarks(remarks)

    record = {
        "student_id": canonical_id,
        "date": iso_date,
        "status": normalized_status,
        "remarks": cleaned_remarks,
    }

    df = _load_attendance_df(data_dir=data_dir)
    if not df.empty:
        dup_mask = (df["student_id"].str.upper() == canonical_id.upper()) & (df["date"] == iso_date)
        if dup_mask.any():
            raise DuplicateRecordError(
                f"Attendance for student '{canonical_id}' on '{iso_date}' already exists. "
                "Use update_attendance() to modify it."
            )

    updated_df = append_rows(df, [record], ATTENDANCE_COLUMNS, ATTENDANCE_DTYPES)
    write_csv_safe(_attendance_path(data_dir), updated_df, ATTENDANCE_COLUMNS)
    logger.info("Recorded attendance student='%s' date='%s' status='%s'", canonical_id, iso_date, normalized_status)
    return dict(record)


def record_bulk_attendance(
    records: Sequence[Mapping[str, Any]],
    *,
    overwrite: bool = False,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Atomically record multiple daily attendance entries (all-or-nothing validation).

    Args:
        records: Non-empty sequence of dicts with ``student_id``, ``date``, ``status``,
            and optional ``remarks``.
        overwrite: When ``True``, updates existing ``(student_id, date)`` entries in place.
        data_dir: Optional directory override for CSV storage.

    Returns:
        List of persisted attendance record dictionaries.

    Raises:
        ValidationError: If ``records`` is empty, malformed, or contains duplicate keys.
        RecordNotFoundError: If any ``student_id`` is not registered.
        DuplicateRecordError: If ``overwrite=False`` and a record already exists.
        DataStorageError: If CSV persistence fails.
    """
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or len(records) == 0:
        raise ValidationError("'records' must be a non-empty sequence of attendance entries.")

    canonical_map = {
        s["student_id"].upper(): s["student_id"]
        for s in get_all_students(sort_by=None, data_dir=data_dir)
    }

    validated_records: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()

    for idx, entry in enumerate(records):
        if not isinstance(entry, Mapping):
            raise ValidationError(f"Attendance entry at index {idx} must be a dictionary.")
        for required in ("student_id", "date", "status"):
            if required not in entry:
                raise ValidationError(
                    f"Attendance entry at index {idx} is missing '{required}'.",
                    field=required,
                )

        cleaned_id = validate_student_id(entry["student_id"])
        canonical_id = canonical_map.get(cleaned_id.upper())
        if canonical_id is None:
            raise RecordNotFoundError(f"Student with ID '{cleaned_id}' was not found.")

        iso_date = validate_date(entry["date"], field="date")
        normalized_status = validate_attendance_status(entry["status"])
        cleaned_remarks = validate_remarks(entry.get("remarks", ""))

        key = (canonical_id.upper(), iso_date)
        if key in seen_keys:
            raise ValidationError(
                f"Duplicate attendance entry in batch for student '{canonical_id}' on '{iso_date}'."
            )
        seen_keys.add(key)

        validated_records.append(
            {
                "student_id": canonical_id,
                "date": iso_date,
                "status": normalized_status,
                "remarks": cleaned_remarks,
            }
        )

    df = _load_attendance_df(data_dir=data_dir)
    new_rows: list[dict[str, Any]] = []

    for rec in validated_records:
        if not df.empty:
            mask = (df["student_id"].str.upper() == rec["student_id"].upper()) & (
                df["date"] == rec["date"]
            )
            if mask.any():
                if not overwrite:
                    raise DuplicateRecordError(
                        f"Attendance for student '{rec['student_id']}' on '{rec['date']}' already exists."
                    )
                target_idx = df.index[mask][0]
                df.at[target_idx, "status"] = rec["status"]
                df.at[target_idx, "remarks"] = rec["remarks"]
                continue
        new_rows.append(rec)

    if new_rows:
        df = append_rows(df, new_rows, ATTENDANCE_COLUMNS, ATTENDANCE_DTYPES)

    write_csv_safe(_attendance_path(data_dir), df, ATTENDANCE_COLUMNS)
    logger.info("Bulk recorded %d attendance entries (overwrite=%s)", len(validated_records), overwrite)
    return validated_records


def update_attendance(
    student_id: str,
    attendance_date: str | date,
    status: str,
    *,
    remarks: str | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Update an existing attendance record. Keeps existing ``remarks`` when ``remarks=None``.

    Raises:
        ValidationError: If inputs are invalid.
        RecordNotFoundError: If the student or target attendance record does not exist.
        DataStorageError: If reading or writing CSV files fails.
    """
    student = get_student_by_id(student_id, data_dir=data_dir)
    canonical_id = student["student_id"]
    iso_date = validate_date(attendance_date, field="date")
    normalized_status = validate_attendance_status(status)
    cleaned_remarks = validate_remarks(remarks) if remarks is not None else None

    df = _load_attendance_df(data_dir=data_dir)
    if df.empty:
        raise RecordNotFoundError(
            f"No attendance record found for student '{canonical_id}' on '{iso_date}'."
        )

    mask = (df["student_id"].str.upper() == canonical_id.upper()) & (df["date"] == iso_date)
    matches = df.index[mask]
    if len(matches) == 0:
        raise RecordNotFoundError(
            f"No attendance record found for student '{canonical_id}' on '{iso_date}'."
        )

    idx = matches[0]
    df.at[idx, "status"] = normalized_status
    if cleaned_remarks is not None:
        df.at[idx, "remarks"] = cleaned_remarks

    write_csv_safe(_attendance_path(data_dir), df, ATTENDANCE_COLUMNS)
    updated_record = _row_to_attendance_dict(df.loc[idx])
    logger.info("Updated attendance student='%s' date='%s' status='%s'", canonical_id, iso_date, normalized_status)
    return updated_record


def get_student_attendance(
    student_id: str,
    *,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return attendance records for a registered student, sorted ascending by date.

    Raises:
        ValidationError: If ``student_id`` or date range is invalid.
        RecordNotFoundError: If ``student_id`` is not registered.
        DataStorageError: If reading CSV files fails.
    """
    student = get_student_by_id(student_id, data_dir=data_dir)
    df = _filter_date_range(
        _load_attendance_df(data_dir=data_dir),
        start_date=start_date,
        end_date=end_date,
    )
    if df.empty:
        return []

    filtered = df[df["student_id"].str.upper() == student["student_id"].upper()].sort_values(
        by="date", ascending=True
    )
    return [_row_to_attendance_dict(row) for _, row in filtered.iterrows()]


def get_attendance_by_date(
    attendance_date: str | date,
    *,
    include_student_details: bool = True,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return all attendance records for ``attendance_date``, sorted by ``student_id``."""
    iso_date = validate_date(attendance_date, field="date")
    df = _load_attendance_df(data_dir=data_dir)
    if df.empty:
        return []

    filtered = df[df["date"] == iso_date].sort_values(by="student_id", ascending=True)
    if filtered.empty:
        return []

    student_lookup: dict[str, dict[str, Any]] = {}
    if include_student_details:
        student_lookup = {
            s["student_id"].upper(): s for s in get_all_students(sort_by=None, data_dir=data_dir)
        }

    results: list[dict[str, Any]] = []
    for _, row in filtered.iterrows():
        entry = _row_to_attendance_dict(row)
        if include_student_details:
            info = student_lookup.get(entry["student_id"].upper())
            entry["full_name"] = info["full_name"] if info else "Unknown"
            entry["course"] = info["course"] if info else ""
            entry["semester"] = info["semester"] if info else None
            entry["section"] = info["section"] if info else ""
        results.append(entry)
    return results


def calculate_attendance_percentage(
    student_id: str,
    *,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> float:
    """Return ``(Present Classes / Total Classes) * 100`` rounded to 2 decimals, or ``0.0`` if 0 classes."""
    records = get_student_attendance(
        student_id,
        start_date=start_date,
        end_date=end_date,
        data_dir=data_dir,
    )
    total_classes = len(records)
    if total_classes == 0:
        return 0.0
    present_classes = sum(1 for rec in records if rec["status"] == "Present")
    return round((present_classes / total_classes) * 100.0, 2)


def get_attendance_shortage_students(
    threshold: float | None = None,
    *,
    include_zero_classes: bool = False,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return students whose attendance percentage is below ``threshold`` (default 75.0%).

    Students with zero recorded classes are excluded unless ``include_zero_classes=True``.
    Results are sorted by ``attendance_percentage`` ascending, then ``student_id``.
    """
    effective_threshold = (
        validate_threshold(threshold)
        if threshold is not None
        else float(DEFAULT_ATTENDANCE_THRESHOLD)
    )
    students = get_all_students(
        course=course,
        semester=semester,
        section=section,
        sort_by="student_id",
        data_dir=data_dir,
    )
    df = _filter_date_range(
        _load_attendance_df(data_dir=data_dir),
        start_date=start_date,
        end_date=end_date,
    )

    shortages: list[dict[str, Any]] = []
    for student in students:
        stats = _student_attendance_stats(student, df, effective_threshold)
        if stats["total_classes"] == 0 and not include_zero_classes:
            continue
        if stats["attendance_percentage"] < effective_threshold:
            stats["shortfall"] = round(effective_threshold - stats["attendance_percentage"], 2)
            shortages.append(stats)

    shortages.sort(key=lambda item: (item["attendance_percentage"], item["student_id"]))
    return shortages


def get_attendance_summary(
    student_id: str | None = None,
    *,
    threshold: float | None = None,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Generate an attendance summary for a single student or across all registered students."""
    effective_threshold = (
        validate_threshold(threshold)
        if threshold is not None
        else float(DEFAULT_ATTENDANCE_THRESHOLD)
    )
    df = _filter_date_range(
        _load_attendance_df(data_dir=data_dir),
        start_date=start_date,
        end_date=end_date,
    )

    if student_id is not None:
        student = get_student_by_id(student_id, data_dir=data_dir)
        return _student_attendance_stats(student, df, effective_threshold)

    students = get_all_students(sort_by="student_id", data_dir=data_dir)
    student_summaries = [_student_attendance_stats(s, df, effective_threshold) for s in students]

    recorded_percentages = [
        item["attendance_percentage"] for item in student_summaries if item["total_classes"] > 0
    ]
    total_records = sum(item["total_classes"] for item in student_summaries)
    total_present = sum(item["present_classes"] for item in student_summaries)
    shortage_count = sum(1 for item in student_summaries if item["below_threshold"])
    avg_percentage = round(float(np.mean(recorded_percentages)), 2) if recorded_percentages else 0.0

    return {
        "threshold": effective_threshold,
        "total_students": len(students),
        "students_with_records": len(recorded_percentages),
        "total_records": total_records,
        "total_present": total_present,
        "total_absent": total_records - total_present,
        "average_attendance_percentage": avg_percentage,
        "shortage_count": shortage_count,
        "students": student_summaries,
    }


_SUBJECT_TAG_PATTERN = re.compile(r"^\[([^\[\]]+)\]")


def _extract_subject_label(remarks: Any) -> str:
    """Extract an optional leading ``[Subject]`` tag from attendance remarks."""
    if pd.isna(remarks):
        return "General / Daily"
    text = str(remarks).strip()
    match = _SUBJECT_TAG_PATTERN.match(text)
    if match:
        label = match.group(1).strip()
        if label:
            return label
    return "General / Daily"


def get_subject_attendance_summary(
    *,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Aggregate attendance records by subject/session tag extracted from ``remarks``.

    Untagged daily attendance records are grouped under ``"General / Daily"``.
    Preserves the existing ``attendance.csv`` schema with zero breaking changes.
    """
    df = _filter_date_range(
        _load_attendance_df(data_dir=data_dir),
        start_date=start_date,
        end_date=end_date,
    )
    if df.empty:
        return []

    working = df.copy()
    working["subject_group"] = working["remarks"].map(_extract_subject_label)

    summaries: list[dict[str, Any]] = []
    for subject_label, group in working.groupby("subject_group", sort=True):
        total = int(len(group))
        present = int((group["status"] == "Present").sum())
        absent = total - present
        unique_students = int(group["student_id"].str.upper().nunique())
        pct = round((present / total) * 100.0, 2) if total > 0 else 0.0
        summaries.append(
            {
                "subject": str(subject_label),
                "students_covered": unique_students,
                "total_records": total,
                "present_records": present,
                "absent_records": absent,
                "attendance_percentage": pct,
            }
        )

    return summaries
