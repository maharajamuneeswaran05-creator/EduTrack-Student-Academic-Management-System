"""Unit tests for regex and domain validators in backend/validation.py."""

from __future__ import annotations

from datetime import date, datetime

import numpy as np
import pytest

from backend.config import get_data_path
from backend.exceptions import ValidationError
from backend.validation import (
    validate_attendance_status,
    validate_course,
    validate_date,
    validate_email,
    validate_full_name,
    validate_marks,
    validate_percentage,
    validate_phone_number,
    validate_remarks,
    validate_section,
    validate_semester,
    validate_student_id,
    validate_student_payload,
    validate_subject,
    validate_threshold,
)


class TestStudentIdValidation:
    @pytest.mark.parametrize("valid_id", ["STU001", "2026_CS-01", "abc", "A" * 20])
    def test_valid_student_ids(self, valid_id: str) -> None:
        assert validate_student_id(f"  {valid_id}  ") == valid_id

    @pytest.mark.parametrize(
        "invalid_id",
        ["", "   ", "AB", "-STU001", "_STU001", "STU 001", "STU@001", "A" * 21, 12345, None],
    )
    def test_invalid_student_ids(self, invalid_id: object) -> None:
        with pytest.raises(ValidationError) as exc_info:
            validate_student_id(invalid_id)
        assert exc_info.value.field == "student_id"


class TestEmailAndPhoneValidation:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("Alice.Smith@Example.EDU", "alice.smith@example.edu"),
            ("  user+tag@sub.domain.org  ", "user+tag@sub.domain.org"),
            ("a1@b2.co", "a1@b2.co"),
        ],
    )
    def test_valid_emails(self, raw: str, expected: str) -> None:
        assert validate_email(raw) == expected

    @pytest.mark.parametrize(
        "invalid_email",
        [
            "",
            "plainaddress",
            "@missinglocal.com",
            "user@",
            "user@domain",
            "user..name@example.com",
            "user name@example.com",
            "user@.example.com",
            12345,
        ],
    )
    def test_invalid_emails(self, invalid_email: object) -> None:
        with pytest.raises(ValidationError) as exc_info:
            validate_email(invalid_email)
        assert exc_info.value.field == "email"

    @pytest.mark.parametrize(
        "valid_phone",
        [
            "9876543210",
            "+91-9876543210",
            "(555) 123-4567",
            "(555)123-4567",
            "+1 (555) 123-4567",
            "+1 800 555 0199",
            "001234567890",
        ],
    )
    def test_valid_phones(self, valid_phone: str) -> None:
        assert validate_phone_number(f" {valid_phone} ") == valid_phone

    @pytest.mark.parametrize(
        "invalid_phone",
        [
            "",
            "12345",
            "987654321",
            "1234567890123456",
            "98765abcde",
            "9876)(543210",
            "(555 123-4567",
            "98765--43210",
            True,
            None,
            9876543210,
        ],
    )
    def test_invalid_phones(self, invalid_phone: object) -> None:
        with pytest.raises(ValidationError) as exc_info:
            validate_phone_number(invalid_phone)
        assert exc_info.value.field == "phone_number"


class TestAcademicFieldValidators:
    def test_full_name_normalization_and_rejection(self) -> None:
        assert validate_full_name("  Clara   O'Neil-Smith  ") == "Clara O'Neil-Smith"
        assert validate_full_name("Dr. A. K. Rao") == "Dr. A. K. Rao"
        for bad_name in ("John123", "A", "A---", "A...", "Alice--Bob", "Alice-"):
            with pytest.raises(ValidationError):
                validate_full_name(bad_name)

    def test_semester_validation(self) -> None:
        assert validate_semester(1) == 1
        assert validate_semester(" 6 ") == 6
        assert validate_semester(12) == 12
        assert validate_semester(np.int64(4)) == 4
        assert type(validate_semester(np.int64(4))) is int
        for bad in (0, -1, 13, 3.5, "3.5", True, False, np.bool_(True), None, "abc"):
            with pytest.raises(ValidationError):
                validate_semester(bad)

    def test_section_course_and_subject(self) -> None:
        assert validate_section(" b1 ") == "B1"
        assert validate_course("  B.Tech   AI & DS ") == "B.Tech AI & DS"
        assert validate_subject("  C++  Programming ") == "C++ Programming"
        with pytest.raises(ValidationError):
            validate_section("A B")
        with pytest.raises(ValidationError):
            validate_subject("")

    def test_date_validation(self) -> None:
        assert validate_date("2024-02-29") == "2024-02-29"
        assert validate_date(date(2026, 10, 5)) == "2026-10-05"
        assert validate_date(datetime(2026, 10, 5, 14, 30)) == "2026-10-05"
        for bad in ("2026-02-30", "05-10-2026", "2026/10/05", "", None):
            with pytest.raises(ValidationError):
                validate_date(bad)

    def test_attendance_status_and_remarks(self) -> None:
        assert validate_attendance_status("present") == "Present"
        assert validate_attendance_status("  ABSENT ") == "Absent"
        assert validate_remarks(None) == ""
        assert validate_remarks("  Medical   leave ") == "Medical leave"
        with pytest.raises(ValidationError):
            validate_attendance_status("Excused")
        with pytest.raises(ValidationError):
            validate_remarks("x" * 251)
        for formula_remark in ("=SUM(A1:A2)", "@CMD", "\t=1+1", "\r=1+1"):
            with pytest.raises(ValidationError):
                validate_remarks(formula_remark)

    def test_get_data_path_rejects_traversal(self) -> None:
        for unsafe in ("", ".", "..", "../secret.csv", "sub/file.csv", "sub\\file.csv"):
            with pytest.raises(ValidationError):
                get_data_path(unsafe)

    def test_marks_percentage_and_threshold(self) -> None:
        assert validate_marks(85.5, 100) == (85.5, 100.0)
        assert validate_marks(0, 50) == (0.0, 50.0)
        assert validate_marks(50, 50) == (50.0, 50.0)
        assert validate_percentage(75) == 75.0
        assert validate_threshold(75.0) == 75.0

        for bad_marks, bad_max in [
            (-1, 100),
            (101, 100),
            (50, 0),
            (50, -10),
            (float("nan"), 100),
            (float("inf"), 100),
            (True, 100),
            ("abc", 100),
        ]:
            with pytest.raises(ValidationError):
                validate_marks(bad_marks, bad_max)

        with pytest.raises(ValidationError):
            validate_threshold(105.0)
        with pytest.raises(ValidationError):
            validate_percentage(-0.1)


class TestStudentPayloadValidation:
    def test_complete_payload_valid(self, sample_student_data: dict) -> None:
        cleaned = validate_student_payload(sample_student_data, partial=False)
        assert cleaned["student_id"] == "STU2026101"
        assert cleaned["email"] == "priya.kulkarni@example.edu"
        assert cleaned["semester"] == 3

    def test_missing_and_unknown_fields_rejected(self, sample_student_data: dict) -> None:
        incomplete = dict(sample_student_data)
        del incomplete["email"]
        with pytest.raises(ValidationError):
            validate_student_payload(incomplete, partial=False)

        with_extra = dict(sample_student_data)
        with_extra["nickname"] = "PK"
        with pytest.raises(ValidationError):
            validate_student_payload(with_extra, partial=False)

    def test_partial_payload_rules(self) -> None:
        assert validate_student_payload({"semester": "4", "section": "b"}, partial=True) == {
            "semester": 4,
            "section": "B",
        }
        with pytest.raises(ValidationError):
            validate_student_payload({}, partial=True)
        with pytest.raises(ValidationError):
            validate_student_payload({"student_id": "STU999"}, partial=True)
