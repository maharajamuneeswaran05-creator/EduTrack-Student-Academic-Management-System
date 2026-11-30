"""Unit tests for Module C: Marks Management, Analytics, and Academic Reports."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from backend.analytics import (
    get_at_risk_students,
    get_class_overview,
    get_course_distribution,
    get_subject_performance_summary,
    get_top_performers,
)
from backend.attendance import record_bulk_attendance
from backend.config import get_data_path
from backend.exceptions import (
    DataStorageError,
    DuplicateRecordError,
    RecordNotFoundError,
    ValidationError,
)
from backend.marks import (
    add_marks,
    calculate_grade,
    calculate_percentage,
    calculate_student_percentage,
    calculate_total_marks,
    get_semester_result_summary,
    get_student_marks,
    update_marks,
)
from utils.reports import (
    export_report_to_csv,
    format_student_report_text,
    generate_student_academic_report,
    report_rows_to_csv_string,
)


def test_add_and_update_valid_marks_with_subject_max_validation(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    # Mathematics defaults to configured max_marks=100.0; semester defaults to student's (3)
    m1 = add_marks("STU001", "Mathematics", 92.5, data_dir=temp_data_dir)
    assert m1["semester"] == 3
    assert m1["max_marks"] == 100.0
    assert m1["percentage"] == 92.5
    assert m1["grade"] == "A+"

    # Python Lab has configured max_marks=50.0 in backend.config.SUBJECT_MAX_MARKS
    m2 = add_marks("STU001", "Python Lab", 45.0, data_dir=temp_data_dir)
    assert m2["max_marks"] == 50.0
    assert m2["percentage"] == 90.0
    assert m2["grade"] == "A+"

    # Update marks keeps existing max_marks=50.0 and validates against it
    updated = update_marks("STU001", "python lab", 48.0, data_dir=temp_data_dir)
    assert updated["marks_obtained"] == 48.0
    assert updated["max_marks"] == 50.0
    assert updated["percentage"] == 96.0

    marks = get_student_marks("STU001", data_dir=temp_data_dir)
    assert len(marks) == 2


def test_invalid_marks_and_duplicate_entries_rejected(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    # Exceeds configured Python Lab max (50.0)
    with pytest.raises(ValidationError):
        add_marks("STU001", "Python Lab", 55.0, data_dir=temp_data_dir)

    # Explicit max_marks conflicting with configured SUBJECT_MAX_MARKS (Python Lab = 50.0) rejected
    with pytest.raises(ValidationError) as exc_info:
        add_marks("STU001", "Python Lab", 90.0, max_marks=100.0, data_dir=temp_data_dir)
    assert exc_info.value.field == "max_marks"

    # Unlisted subject accepts explicit custom max_marks
    physics = add_marks("STU001", "Physics", 45.0, max_marks=50.0, data_dir=temp_data_dir)
    assert physics["max_marks"] == 50.0
    assert physics["percentage"] == 90.0

    # Exceeds default max (100.0)
    with pytest.raises(ValidationError):
        add_marks("STU001", "Mathematics", 101.0, data_dir=temp_data_dir)

    # Negative marks rejected
    with pytest.raises(ValidationError):
        add_marks("STU001", "Mathematics", -5.0, data_dir=temp_data_dir)

    # Invalid custom max_marks rejected
    with pytest.raises(ValidationError):
        add_marks("STU001", "Physics", 10.0, max_marks=0, data_dir=temp_data_dir)

    # Unknown student rejected
    with pytest.raises(RecordNotFoundError):
        add_marks("STU999", "Mathematics", 80.0, data_dir=temp_data_dir)

    # Duplicate (student_id, semester, subject) rejected
    add_marks("STU001", "Mathematics", 80.0, data_dir=temp_data_dir)
    with pytest.raises(DuplicateRecordError):
        add_marks("STU001", "mathematics", 85.0, data_dir=temp_data_dir)

    # Updating non-existent subject entry raises RecordNotFoundError
    with pytest.raises(RecordNotFoundError):
        update_marks("STU001", "Operating Systems", 70.0, data_dir=temp_data_dir)


def test_percentage_and_grade_calculations() -> None:
    assert calculate_percentage(0, 0) == 0.0
    assert calculate_percentage(45, 50) == 90.0
    assert calculate_percentage(2, 3) == 66.67

    with pytest.raises(ValidationError):
        calculate_percentage(105, 100)
    with pytest.raises(ValidationError):
        calculate_percentage(-1, 100)

    # Boundary grade checks on default scale
    assert calculate_grade(100.0) == "A+"
    assert calculate_grade(90.0) == "A+"
    assert calculate_grade(89.99) == "A"
    assert calculate_grade(80.0) == "A"
    assert calculate_grade(70.0) == "B+"
    assert calculate_grade(60.0) == "B"
    assert calculate_grade(50.0) == "C"
    assert calculate_grade(40.0) == "D"
    assert calculate_grade(39.99) == "F"
    assert calculate_grade(0.0) == "F"

    # Custom configurable grading scale (even passed unsorted)
    custom_scale = [(0.0, "Fail"), (50.0, "Pass"), (85.0, "Distinction")]
    assert calculate_grade(88.0, grading_scale=custom_scale) == "Distinction"
    assert calculate_grade(60.0, grading_scale=custom_scale) == "Pass"
    assert calculate_grade(49.0, grading_scale=custom_scale) == "Fail"

    with pytest.raises(ValidationError):
        calculate_grade(101.0)
    with pytest.raises(ValidationError):
        calculate_grade(-1.0)


def test_total_marks_and_semester_result_summaries(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    # Student with no marks yet
    empty_summary = get_semester_result_summary("STU003", data_dir=temp_data_dir)
    assert empty_summary["result_status"] == "No Marks Recorded"
    assert empty_summary["grade"] == "N/A"
    assert calculate_student_percentage("STU003", data_dir=temp_data_dir) == 0.0

    # STU001 passes all subjects
    add_marks("STU001", "Python Programming", 90.0, data_dir=temp_data_dir)
    add_marks("STU001", "Python Lab", 45.0, data_dir=temp_data_dir)
    totals = calculate_total_marks("STU001", semester=3, data_dir=temp_data_dir)
    assert totals["total_marks_obtained"] == 135.0
    assert totals["total_max_marks"] == 150.0
    assert calculate_student_percentage("STU001", semester=3, data_dir=temp_data_dir) == 90.0

    s1 = get_semester_result_summary("STU001", data_dir=temp_data_dir)
    assert s1["result_status"] == "Pass"
    assert s1["grade"] == "A+"
    assert s1["failed_subjects"] == []

    # STU002 has >40% overall but fails one subject -> Fail
    add_marks("STU002", "Python Programming", 70.0, data_dir=temp_data_dir)
    add_marks("STU002", "Data Structures", 30.0, data_dir=temp_data_dir)
    s2 = get_semester_result_summary("STU002", data_dir=temp_data_dir)
    assert s2["percentage"] == 50.0
    assert s2["result_status"] == "Fail"
    assert s2["failed_subjects"] == ["Data Structures"]
    assert s2["highest_subject"]["subject"] == "Python Programming"
    assert s2["lowest_subject"]["subject"] == "Data Structures"


def test_analytics_and_student_report_generation(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    record_bulk_attendance(
        [
            {"student_id": "STU001", "date": "2026-10-01", "status": "Present"},
            {"student_id": "STU001", "date": "2026-10-02", "status": "Present"},
            {"student_id": "STU002", "date": "2026-10-01", "status": "Present"},
            {"student_id": "STU002", "date": "2026-10-02", "status": "Absent"},
        ],
        data_dir=temp_data_dir,
    )
    add_marks("STU001", "Mathematics", 92.0, data_dir=temp_data_dir)
    add_marks("STU002", "Mathematics", 35.0, data_dir=temp_data_dir)

    overview = get_class_overview(data_dir=temp_data_dir)
    assert overview["total_students"] == 3
    assert overview["attendance_shortage_count"] == 1
    assert overview["pass_count"] == 1
    assert overview["fail_count"] == 1
    assert overview["no_marks_count"] == 1

    subj_stats = get_subject_performance_summary(data_dir=temp_data_dir)
    assert len(subj_stats) == 1
    assert subj_stats[0]["subject"] == "Mathematics"
    assert subj_stats[0]["average_percentage"] == 63.5

    top = get_top_performers(limit=2, data_dir=temp_data_dir)
    assert [row["student_id"] for row in top] == ["STU001", "STU002"]
    assert top[0]["rank"] == 1

    at_risk = get_at_risk_students(data_dir=temp_data_dir)
    assert [row["student_id"] for row in at_risk] == ["STU002"]
    assert len(at_risk[0]["risk_reasons"]) >= 2

    dist = get_course_distribution(data_dir=temp_data_dir)
    assert len(dist) == 2

    # Full individual academic report & exports
    report = generate_student_academic_report("STU001", data_dir=temp_data_dir)
    assert report["standing"]["attendance_status"] == "Satisfactory"
    assert report["standing"]["academic_status"] == "Pass"

    text_card = format_student_report_text(report)
    assert "EDUTRACK - STUDENT ACADEMIC REPORT" in text_card
    assert "STU001" in text_card
    assert "Mathematics" in text_card

    csv_str = report_rows_to_csv_string(top)
    assert "student_id" in csv_str and "STU001" in csv_str

    export_file = export_report_to_csv(top, temp_data_dir / "exports" / "top.csv")
    assert export_file.exists()


def test_multi_semester_marks_corrupted_max_and_numpy_scalars(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    add_marks("STU001", "Mathematics", 80.0, semester=np.int64(2), data_dir=temp_data_dir)
    add_marks("STU001", "Mathematics", 95.0, semester=3, data_dir=temp_data_dir)

    sem2 = get_student_marks("STU001", semester=2, data_dir=temp_data_dir)
    sem3 = get_student_marks("STU001", semester=3, data_dir=temp_data_dir)
    all_marks = get_student_marks("STU001", data_dir=temp_data_dir)
    assert len(sem2) == 1 and sem2[0]["marks_obtained"] == 80.0
    assert len(sem3) == 1 and sem3[0]["marks_obtained"] == 95.0
    assert len(all_marks) == 2

    top_np = get_top_performers(limit=np.int64(2), data_dir=temp_data_dir)
    assert len(top_np) == 1

    # Corrupted marks.csv with max_marks <= 0 raises DataStorageError instead of inf/NaN
    (temp_data_dir / "marks.csv").write_text(
        "student_id,semester,subject,marks_obtained,max_marks\n"
        "STU001,3,Mathematics,50.0,0.0\n",
        encoding="utf-8",
    )
    with pytest.raises(DataStorageError):
        get_student_marks("STU001", data_dir=temp_data_dir)
    with pytest.raises(DataStorageError):
        get_subject_performance_summary(data_dir=temp_data_dir)


def test_empty_analytics_invalid_inputs_and_csv_export_security(temp_data_dir: Path) -> None:
    overview = get_class_overview(data_dir=temp_data_dir)
    assert overview["total_students"] == 0
    assert overview["pass_rate"] == 0.0
    assert get_subject_performance_summary(data_dir=temp_data_dir) == []
    assert get_top_performers(data_dir=temp_data_dir) == []
    assert get_at_risk_students(data_dir=temp_data_dir) == []
    assert get_course_distribution(data_dir=temp_data_dir) == []

    with pytest.raises(ValidationError):
        get_top_performers(limit=0, data_dir=temp_data_dir)
    with pytest.raises(ValidationError):
        get_top_performers(limit=True, data_dir=temp_data_dir)
    with pytest.raises(ValidationError):
        calculate_grade(80.0, grading_scale=[])
    with pytest.raises(ValidationError):
        format_student_report_text({"student": {}})
    with pytest.raises(ValidationError):
        export_report_to_csv([], temp_data_dir / "empty.csv")

    # CSV formula injection neutralization in report exports
    unsafe_rows = [
        {"student_id": "STU001", "phone": "+91-9876543210", "note": "=CMD|' /C calc'!A0"}
    ]
    safe_csv = report_rows_to_csv_string(unsafe_rows)
    assert "'+91-9876543210" in safe_csv
    assert "'=CMD|' /C calc'!A0" in safe_csv

    # Refuses to overwrite core EduTrack CSV files
    with pytest.raises(ValidationError):
        export_report_to_csv(unsafe_rows, get_data_path("students.csv"))
