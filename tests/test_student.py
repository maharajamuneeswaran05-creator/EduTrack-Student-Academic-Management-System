"""Unit tests for Module A: Student Management."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from backend.attendance import get_student_attendance, record_attendance
from backend.exceptions import (
    DataStorageError,
    DuplicateRecordError,
    RecordNotFoundError,
    ValidationError,
)
from backend.marks import add_marks, get_student_marks
from backend.student import (
    add_student,
    delete_student,
    get_all_students,
    get_student_by_id,
    search_students,
    student_exists,
    update_student,
)


def test_valid_student_registration_and_persistence(
    temp_data_dir: Path, sample_student_data: dict[str, Any]
) -> None:
    created = add_student(sample_student_data, data_dir=temp_data_dir)
    assert created["student_id"] == "STU2026101"
    assert created["semester"] == 3
    assert isinstance(created["semester"], int)
    assert (temp_data_dir / "students.csv").exists()

    fetched = get_student_by_id("STU2026101", data_dir=temp_data_dir)
    assert fetched == created
    assert student_exists("stu2026101", data_dir=temp_data_dir) is True


def test_add_student_via_keyword_arguments(temp_data_dir: Path) -> None:
    created = add_student(
        student_id="STU_KW_01",
        full_name="Devika Rao",
        email="DEVIKA.RAO@EXAMPLE.EDU",
        phone_number="9876512345",
        course="B.Sc Data Science",
        semester=2,
        section="b",
        admission_date="2025-08-15",
        data_dir=temp_data_dir,
    )
    assert created["email"] == "devika.rao@example.edu"
    assert created["section"] == "B"


def test_duplicate_student_id_rejected(
    temp_data_dir: Path, sample_student_data: dict[str, Any]
) -> None:
    add_student(sample_student_data, data_dir=temp_data_dir)

    duplicate_case = dict(sample_student_data)
    duplicate_case["student_id"] = sample_student_data["student_id"].lower()
    duplicate_case["email"] = "other.student@example.edu"

    with pytest.raises(DuplicateRecordError):
        add_student(duplicate_case, data_dir=temp_data_dir)


def test_duplicate_email_rejected(
    temp_data_dir: Path, sample_student_data: dict[str, Any]
) -> None:
    add_student(sample_student_data, data_dir=temp_data_dir)

    duplicate_email = dict(sample_student_data)
    duplicate_email["student_id"] = "STU2026999"
    duplicate_email["email"] = sample_student_data["email"].upper()

    with pytest.raises(DuplicateRecordError):
        add_student(duplicate_email, data_dir=temp_data_dir)


def test_invalid_email_and_incomplete_input_rejected(
    temp_data_dir: Path, sample_student_data: dict[str, Any]
) -> None:
    bad_email = dict(sample_student_data, email="not-a-valid-email")
    with pytest.raises(ValidationError) as exc_info:
        add_student(bad_email, data_dir=temp_data_dir)
    assert exc_info.value.field == "email"

    incomplete = dict(sample_student_data)
    del incomplete["phone_number"]
    with pytest.raises(ValidationError):
        add_student(incomplete, data_dir=temp_data_dir)


def test_get_all_students_and_filters(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    all_rows = get_all_students(data_dir=temp_data_dir)
    assert [s["student_id"] for s in all_rows] == ["STU001", "STU002", "STU003"]

    bca_only = get_all_students(course="bca", data_dir=temp_data_dir)
    assert len(bca_only) == 1
    assert bca_only[0]["student_id"] == "STU003"

    sem3_sec_b = get_all_students(semester=3, section="b", data_dir=temp_data_dir)
    assert [s["student_id"] for s in sem3_sec_b] == ["STU002"]


def test_search_students_by_id_or_name(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    by_id = search_students("002", data_dir=temp_data_dir)
    assert [s["student_id"] for s in by_id] == ["STU002"]

    by_name = search_students("clara", data_dir=temp_data_dir)
    assert [s["student_id"] for s in by_name] == ["STU003"]

    assert search_students("   ", data_dir=temp_data_dir) == []
    assert search_students("nonexistent", data_dir=temp_data_dir) == []


def test_update_student_success_and_constraints(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    updated = update_student(
        "STU001",
        {"semester": 4, "section": "c", "phone_number": "+91-9999988888"},
        data_dir=temp_data_dir,
    )
    assert updated["semester"] == 4
    assert updated["section"] == "C"
    assert updated["phone_number"] == "+91-9999988888"

    reloaded = get_student_by_id("STU001", data_dir=temp_data_dir)
    assert reloaded == updated

    # Updating email to another student's email must fail
    with pytest.raises(DuplicateRecordError):
        update_student("STU001", {"email": "bharath.rao@example.edu"}, data_dir=temp_data_dir)

    # Updating student_id is forbidden
    with pytest.raises(ValidationError):
        update_student("STU001", {"student_id": "STU999"}, data_dir=temp_data_dir)

    # Updating nonexistent student raises RecordNotFoundError
    with pytest.raises(RecordNotFoundError):
        update_student("STU404", {"semester": 2}, data_dir=temp_data_dir)


def test_delete_student_with_cascade(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    record_attendance("STU001", "2026-10-05", "Present", data_dir=temp_data_dir)
    add_marks("STU001", "Mathematics", 88.0, data_dir=temp_data_dir)

    assert delete_student("STU001", cascade=True, data_dir=temp_data_dir) is True

    with pytest.raises(RecordNotFoundError):
        get_student_by_id("STU001", data_dir=temp_data_dir)

    # Related attendance and marks for STU001 were cascade-removed
    att_text = (temp_data_dir / "attendance.csv").read_text(encoding="utf-8")
    marks_text = (temp_data_dir / "marks.csv").read_text(encoding="utf-8")
    assert "STU001" not in att_text
    assert "STU001" not in marks_text

    # Remaining students still intact
    remaining_ids = [s["student_id"] for s in get_all_students(data_dir=temp_data_dir)]
    assert remaining_ids == ["STU002", "STU003"]


def test_invalid_or_missing_student_id_handling(temp_data_dir: Path) -> None:
    with pytest.raises(ValidationError):
        get_student_by_id("@@invalid@@", data_dir=temp_data_dir)
    with pytest.raises(RecordNotFoundError):
        get_student_by_id("STU999", data_dir=temp_data_dir)
    with pytest.raises(RecordNotFoundError):
        delete_student("STU999", data_dir=temp_data_dir)
    with pytest.raises(RecordNotFoundError):
        get_student_attendance("STU999", data_dir=temp_data_dir)
    with pytest.raises(RecordNotFoundError):
        get_student_marks("STU999", data_dir=temp_data_dir)


def test_delete_student_non_cascade_and_corrupted_cascade_safety(
    temp_data_dir: Path, registered_students: list[dict[str, Any]]
) -> None:
    record_attendance("STU001", "2026-10-05", "Present", data_dir=temp_data_dir)
    add_marks("STU001", "Mathematics", 85.0, data_dir=temp_data_dir)

    # Corrupt marks.csv -> cascade delete must abort BEFORE removing STU001 from students.csv
    (temp_data_dir / "marks.csv").write_text("bad,header\n1,2\n", encoding="utf-8")
    with pytest.raises(DataStorageError):
        delete_student("STU001", cascade=True, data_dir=temp_data_dir)
    assert student_exists("STU001", data_dir=temp_data_dir) is True

    # Non-cascade delete removes student while keeping existing attendance.csv rows intact
    assert delete_student("STU001", cascade=False, data_dir=temp_data_dir) is True
    assert student_exists("STU001", data_dir=temp_data_dir) is False
    assert "STU001" in (temp_data_dir / "attendance.csv").read_text(encoding="utf-8")


def test_empty_dataset_and_invalid_query_inputs(temp_data_dir: Path) -> None:
    assert get_all_students(data_dir=temp_data_dir) == []
    assert search_students("STU001", data_dir=temp_data_dir) == []

    with pytest.raises(ValidationError):
        get_all_students(sort_by="nonexistent_column", data_dir=temp_data_dir)
    with pytest.raises(ValidationError):
        search_students(12345, data_dir=temp_data_dir)  # type: ignore[arg-type]
