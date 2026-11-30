"""Unit tests for Module B: Attendance Management."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from backend.attendance import (
    calculate_attendance_percentage,
    get_attendance_by_date,
    get_attendance_shortage_students,
    get_attendance_summary,
    get_student_attendance,
    record_attendance,
    record_bulk_attendance,
    update_attendance,
)
from backend.exceptions import (
    DuplicateRecordError,
    RecordNotFoundError,
    ValidationError,
)


def test_record_and_query_student_attendance(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    r1 = record_attendance("stu001", "2026-10-05", "present", data_dir=temp_data_dir)
    r2 = record_attendance(
        "STU001", "2026-10-06", "Absent", remarks="Medical leave", data_dir=temp_data_dir
    )
    assert r1["student_id"] == "STU001"  # canonical casing preserved
    assert r1["status"] == "Present"
    assert r2["remarks"] == "Medical leave"

    history = get_student_attendance("STU001", data_dir=temp_data_dir)
    assert len(history) == 2
    assert [row["date"] for row in history] == ["2026-10-05", "2026-10-06"]

    # Date range filter
    ranged = get_student_attendance(
        "STU001", start_date="2026-10-06", end_date="2026-10-06", data_dir=temp_data_dir
    )
    assert len(ranged) == 1
    assert ranged[0]["status"] == "Absent"


def test_duplicate_attendance_and_invalid_inputs_rejected(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    record_attendance("STU001", "2026-10-05", "Present", data_dir=temp_data_dir)

    with pytest.raises(DuplicateRecordError):
        record_attendance("STU001", "2026-10-05", "Absent", data_dir=temp_data_dir)

    with pytest.raises(RecordNotFoundError):
        record_attendance("STU999", "2026-10-05", "Present", data_dir=temp_data_dir)

    with pytest.raises(ValidationError):
        record_attendance("STU001", "2026-02-30", "Present", data_dir=temp_data_dir)

    with pytest.raises(ValidationError):
        record_attendance("STU001", "2026-10-07", "Maybe", data_dir=temp_data_dir)


def test_update_attendance_and_by_date_view(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    record_attendance("STU001", "2026-10-05", "Absent", remarks="Traffic", data_dir=temp_data_dir)
    record_attendance("STU002", "2026-10-05", "Present", data_dir=temp_data_dir)

    updated = update_attendance("STU001", "2026-10-05", "Present", data_dir=temp_data_dir)
    assert updated["status"] == "Present"
    assert updated["remarks"] == "Traffic"  # preserved when remarks=None

    updated_remarks = update_attendance(
        "STU001", "2026-10-05", "Absent", remarks="Confirmed absent", data_dir=temp_data_dir
    )
    assert updated_remarks["remarks"] == "Confirmed absent"

    by_date = get_attendance_by_date("2026-10-05", data_dir=temp_data_dir)
    assert len(by_date) == 2
    assert by_date[0]["student_id"] == "STU001"
    assert by_date[0]["full_name"] == "Alice Thomas"

    with pytest.raises(RecordNotFoundError):
        update_attendance("STU001", "2026-10-20", "Present", data_dir=temp_data_dir)


def test_attendance_percentage_and_zero_class_handling(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    # Zero classes recorded -> must safely return 0.0 without ZeroDivisionError
    assert calculate_attendance_percentage("STU001", data_dir=temp_data_dir) == 0.0

    # 3 Present out of 4 -> 75.0%
    entries = [
        {"student_id": "STU001", "date": "2026-10-01", "status": "Present"},
        {"student_id": "STU001", "date": "2026-10-02", "status": "Present"},
        {"student_id": "STU001", "date": "2026-10-03", "status": "Absent"},
        {"student_id": "STU001", "date": "2026-10-04", "status": "Present"},
    ]
    record_bulk_attendance(entries, data_dir=temp_data_dir)
    assert calculate_attendance_percentage("STU001", data_dir=temp_data_dir) == 75.0

    # 2 Present out of 3 -> 66.67%
    record_bulk_attendance(
        [
            {"student_id": "STU002", "date": "2026-10-01", "status": "Present"},
            {"student_id": "STU002", "date": "2026-10-02", "status": "Absent"},
            {"student_id": "STU002", "date": "2026-10-03", "status": "Present"},
        ],
        data_dir=temp_data_dir,
    )
    assert calculate_attendance_percentage("STU002", data_dir=temp_data_dir) == 66.67


def test_attendance_shortage_detection_and_summary(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    # STU001: 3/4 = 75.0% (meets 75% threshold)
    # STU002: 2/4 = 50.0% (shortage < 75%)
    # STU003: 0 classes (excluded by default, included if include_zero_classes=True)
    record_bulk_attendance(
        [
            {"student_id": "STU001", "date": "2026-10-01", "status": "Present"},
            {"student_id": "STU001", "date": "2026-10-02", "status": "Present"},
            {"student_id": "STU001", "date": "2026-10-03", "status": "Present"},
            {"student_id": "STU001", "date": "2026-10-04", "status": "Absent"},
            {"student_id": "STU002", "date": "2026-10-01", "status": "Present"},
            {"student_id": "STU002", "date": "2026-10-02", "status": "Absent"},
            {"student_id": "STU002", "date": "2026-10-03", "status": "Present"},
            {"student_id": "STU002", "date": "2026-10-04", "status": "Absent"},
        ],
        data_dir=temp_data_dir,
    )

    shortages = get_attendance_shortage_students(threshold=75.0, data_dir=temp_data_dir)
    assert [s["student_id"] for s in shortages] == ["STU002"]
    assert shortages[0]["attendance_percentage"] == 50.0
    assert shortages[0]["shortfall"] == 25.0
    assert shortages[0]["below_threshold"] is True

    # Higher custom threshold catches both STU002 (50%) and STU001 (75%)
    strict_shortages = get_attendance_shortage_students(threshold=80.0, data_dir=temp_data_dir)
    assert [s["student_id"] for s in strict_shortages] == ["STU002", "STU001"]

    # Include zero-class students explicitly
    with_zero = get_attendance_shortage_students(
        threshold=75.0, include_zero_classes=True, data_dir=temp_data_dir
    )
    assert [s["student_id"] for s in with_zero] == ["STU003", "STU002"]

    # Overall and per-student summaries
    overall = get_attendance_summary(threshold=75.0, data_dir=temp_data_dir)
    assert overall["total_students"] == 3
    assert overall["students_with_records"] == 2
    assert overall["shortage_count"] == 1
    assert overall["average_attendance_percentage"] == 62.5

    single = get_attendance_summary("STU002", threshold=75.0, data_dir=temp_data_dir)
    assert single["below_threshold"] is True
    assert single["present_classes"] == 2
    assert single["absent_classes"] == 2


def test_bulk_attendance_atomic_rollback_and_overwrite(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    # Batch with one bad student ID must leave CSV unchanged
    with pytest.raises(RecordNotFoundError):
        record_bulk_attendance(
            [
                {"student_id": "STU001", "date": "2026-10-10", "status": "Present"},
                {"student_id": "STU999", "date": "2026-10-10", "status": "Present"},
            ],
            data_dir=temp_data_dir,
        )
    assert get_student_attendance("STU001", data_dir=temp_data_dir) == []

    # Insert then overwrite cleanly
    record_bulk_attendance(
        [{"student_id": "STU001", "date": "2026-10-10", "status": "Absent"}],
        data_dir=temp_data_dir,
    )
    record_bulk_attendance(
        [{"student_id": "STU001", "date": "2026-10-10", "status": "Present", "remarks": "Fixed"}],
        overwrite=True,
        data_dir=temp_data_dir,
    )
    rows = get_student_attendance("STU001", data_dir=temp_data_dir)
    assert len(rows) == 1
    assert rows[0]["status"] == "Present"
    assert rows[0]["remarks"] == "Fixed"


def test_attendance_empty_dataset_and_edge_errors(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    assert get_attendance_by_date("2026-10-05", data_dir=temp_data_dir) == []
    assert get_attendance_shortage_students(data_dir=temp_data_dir) == []

    empty_summary = get_attendance_summary(data_dir=temp_data_dir)
    assert empty_summary["total_records"] == 0
    assert empty_summary["average_attendance_percentage"] == 0.0

    # Inverted date range rejected
    with pytest.raises(ValidationError):
        get_student_attendance(
            "STU001", start_date="2026-10-10", end_date="2026-10-05", data_dir=temp_data_dir
        )

    # Empty batch and duplicate keys within same batch rejected
    with pytest.raises(ValidationError):
        record_bulk_attendance([], data_dir=temp_data_dir)
    with pytest.raises(ValidationError):
        record_bulk_attendance(
            [
                {"student_id": "STU001", "date": "2026-10-11", "status": "Present"},
                {"student_id": "STU001", "date": "2026-10-11", "status": "Absent"},
            ],
            data_dir=temp_data_dir,
        )
