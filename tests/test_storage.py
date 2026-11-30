"""Unit tests for Module D: CSV storage, persistence, and corruption handling."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from backend.config import SAMPLE_DATA_DIR, STUDENT_COLUMNS, STUDENT_DTYPES
from backend.exceptions import DataStorageError, ValidationError
from utils.storage import (
    backup_csv,
    ensure_csv_exists,
    initialize_data_files,
    load_sample_data,
    read_csv_safe,
    recover_corrupted_csv,
    restore_csv,
    update_csv_safely,
    write_csv_safe,
)


def test_missing_csv_auto_created_with_headers(tmp_path: Path) -> None:
    csv_path = tmp_path / "nested" / "students.csv"
    assert not csv_path.exists()

    df = read_csv_safe(csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES, auto_create=True)
    assert csv_path.exists()
    assert list(df.columns) == list(STUDENT_COLUMNS)
    assert df.empty


def test_missing_csv_raises_when_auto_create_false(tmp_path: Path) -> None:
    csv_path = tmp_path / "missing.csv"
    with pytest.raises(DataStorageError):
        read_csv_safe(csv_path, STUDENT_COLUMNS, auto_create=False)


def test_write_and_read_preserves_data_types_and_leading_zeros(tmp_path: Path) -> None:
    csv_path = tmp_path / "students.csv"
    df_in = pd.DataFrame(
        [
            {
                "student_id": "STU001",
                "full_name": "Neha Joshi",
                "email": "neha.joshi@example.edu",
                "phone_number": "00919876543210",
                "course": "BCA",
                "semester": 2,
                "section": "A",
                "admission_date": "2025-08-01",
            }
        ],
        columns=list(STUDENT_COLUMNS),
    )
    write_csv_safe(csv_path, df_in, STUDENT_COLUMNS)

    df_out = read_csv_safe(csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)
    assert len(df_out) == 1
    assert df_out.loc[0, "phone_number"] == "00919876543210"
    assert int(df_out.loc[0, "semester"]) == 2


def test_corrupted_csv_empty_file_raises_without_wiping(tmp_path: Path) -> None:
    csv_path = tmp_path / "corrupted.csv"
    csv_path.write_text("", encoding="utf-8")

    with pytest.raises(DataStorageError):
        read_csv_safe(csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)


def test_corrupted_csv_missing_columns_and_bad_types(tmp_path: Path) -> None:
    bad_headers = tmp_path / "bad_headers.csv"
    bad_headers.write_text("col_a,col_b\n1,2\n", encoding="utf-8")
    with pytest.raises(DataStorageError):
        read_csv_safe(bad_headers, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)

    bad_type = tmp_path / "bad_type.csv"
    bad_type.write_text(
        "student_id,full_name,email,phone_number,course,semester,section,admission_date\n"
        "STU001,Test User,test@example.edu,9876543210,BCA,NOT_AN_INT,A,2025-08-01\n",
        encoding="utf-8",
    )
    with pytest.raises(DataStorageError):
        read_csv_safe(bad_type, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)

    float_in_int = tmp_path / "float_in_int.csv"
    float_in_int.write_text(
        "student_id,full_name,email,phone_number,course,semester,section,admission_date\n"
        "STU001,Test User,test@example.edu,9876543210,BCA,3.5,A,2025-08-01\n",
        encoding="utf-8",
    )
    with pytest.raises(DataStorageError):
        read_csv_safe(float_in_int, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)

    nan_float = tmp_path / "nan_float.csv"
    nan_float.write_text("score\nNaN\n", encoding="utf-8")
    with pytest.raises(DataStorageError):
        read_csv_safe(nan_float, ["score"], dtypes={"score": "float64"})

    malformed_parser = tmp_path / "malformed.csv"
    malformed_parser.write_text("a,b\n1,2\n1,2,3,4\n", encoding="utf-8")
    with pytest.raises(DataStorageError):
        read_csv_safe(malformed_parser, ["a", "b"])

    single_row_one_extra = tmp_path / "single_row_one_extra.csv"
    single_row_one_extra.write_text("a,b\n1,2,3\n", encoding="utf-8")
    with pytest.raises(DataStorageError):
        read_csv_safe(single_row_one_extra, ["a", "b"])

    single_row_extra_cols = tmp_path / "single_row_extra.csv"
    single_row_extra_cols.write_text("a,b\n1,2,3,4\n", encoding="utf-8")
    with pytest.raises(DataStorageError):
        read_csv_safe(single_row_extra_cols, ["a", "b"])


def test_write_csv_safe_and_backup_validation(tmp_path: Path) -> None:
    with pytest.raises(DataStorageError):
        write_csv_safe(tmp_path / "bad.csv", pd.DataFrame([{"a": 1}]), ["a", "missing"])

    csv_path = ensure_csv_exists(tmp_path / "sample.csv", ["a", "b"])
    for bad_suffix in ("", "../escape", "dir/sub", "a\\b", "bad..bak"):
        with pytest.raises(DataStorageError):
            backup_csv(csv_path, suffix=bad_suffix)


def test_corrupted_csv_recovery_creates_backup_and_fresh_schema(tmp_path: Path) -> None:
    csv_path = tmp_path / "students.csv"
    csv_path.write_text("bad,header\nfoo,bar\n", encoding="utf-8")

    recovered_df, backup_path = recover_corrupted_csv(
        csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES
    )
    assert recovered_df.empty
    assert list(recovered_df.columns) == list(STUDENT_COLUMNS)
    assert backup_path is not None and backup_path.exists()
    assert "bad,header" in backup_path.read_text(encoding="utf-8")

    # Subsequent safe read succeeds cleanly
    reloaded = read_csv_safe(csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)
    assert reloaded.empty


def test_read_csv_safe_with_recover_corrupted_flag(tmp_path: Path) -> None:
    csv_path = tmp_path / "broken.csv"
    csv_path.write_text("", encoding="utf-8")

    df = read_csv_safe(
        csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES, recover_corrupted=True
    )
    assert df.empty
    backups = list(tmp_path.glob("broken.csv.*.corrupted.bak"))
    assert len(backups) == 1


def test_update_csv_safely_preserves_file_on_updater_exception(tmp_path: Path) -> None:
    csv_path = ensure_csv_exists(tmp_path / "items.csv", ["id", "name"])
    write_csv_safe(csv_path, pd.DataFrame([{"id": "1", "name": "Original"}]), ["id", "name"])

    def _failing_updater(df: pd.DataFrame) -> pd.DataFrame:
        df.loc[0, "name"] = "Mutated"
        raise RuntimeError("Simulated crash before save")

    with pytest.raises(RuntimeError):
        update_csv_safely(csv_path, ["id", "name"], _failing_updater)

    reloaded = read_csv_safe(csv_path, ["id", "name"])
    assert reloaded.loc[0, "name"] == "Original"


def test_backup_and_restore_csv_workflow(tmp_path: Path) -> None:
    csv_path = ensure_csv_exists(tmp_path / "students.csv", STUDENT_COLUMNS)
    original_df = pd.DataFrame(
        [
            {
                "student_id": "STU001",
                "full_name": "Neha Joshi",
                "email": "neha.joshi@example.edu",
                "phone_number": "9876543210",
                "course": "BCA",
                "semester": 2,
                "section": "A",
                "admission_date": "2025-08-01",
            }
        ],
        columns=list(STUDENT_COLUMNS),
    )
    write_csv_safe(csv_path, original_df, STUDENT_COLUMNS)

    backup_path = backup_csv(csv_path, backup_dir=tmp_path / "backups")
    assert backup_path.exists()
    assert backup_path.read_text(encoding="utf-8") == csv_path.read_text(encoding="utf-8")

    # Overwrite target with empty table, then restore from validated backup
    write_csv_safe(csv_path, pd.DataFrame(columns=list(STUDENT_COLUMNS)), STUDENT_COLUMNS)
    assert read_csv_safe(csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES).empty

    restored = restore_csv(backup_path, csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)
    assert len(restored) == 1
    assert restored.loc[0, "student_id"] == "STU001"

    # Restoring from a corrupted backup must fail without damaging target CSV
    bad_backup = tmp_path / "bad.bak"
    bad_backup.write_text("wrong,cols\n1,2\n", encoding="utf-8")
    with pytest.raises(DataStorageError):
        restore_csv(bad_backup, csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)
    assert len(read_csv_safe(csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)) == 1

    # Restoring from missing backup raises DataStorageError
    with pytest.raises(DataStorageError):
        restore_csv(tmp_path / "missing.bak", csv_path, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)


def test_sample_synthetic_data_loads_cleanly_readonly(tmp_path: Path) -> None:
    """Smoke test confirming bundled sample_data CSVs load cleanly and seed runtime data safely."""
    from backend.analytics import get_class_overview
    from backend.attendance import get_attendance_summary
    from backend.marks import get_all_semester_results
    from backend.student import add_student, get_all_students
    from utils.reports import export_report_to_csv

    sample_dir = SAMPLE_DATA_DIR
    students = get_all_students(data_dir=sample_dir)
    assert len(students) == 6

    att = get_attendance_summary(data_dir=sample_dir)
    assert att["total_students"] == 6
    assert att["shortage_count"] == 2

    results = get_all_semester_results(data_dir=sample_dir)
    assert len(results) == 6

    overview = get_class_overview(data_dir=sample_dir)
    assert overview["total_students"] == 6
    assert overview["fail_count"] == 1
    assert overview["no_marks_count"] == 1

    # Runtime initialization creates empty header-only CSVs without overwriting existing data
    runtime_dir = tmp_path / "runtime_data"
    initialized = initialize_data_files(runtime_dir)
    assert set(initialized.keys()) == {"students.csv", "attendance.csv", "marks.csv"}
    assert get_all_students(data_dir=runtime_dir) == []

    # Sample data can populate an empty/initialized runtime directory
    copied = load_sample_data(runtime_dir)
    assert set(copied.keys()) == {"students.csv", "attendance.csv", "marks.csv"}
    assert len(get_all_students(data_dir=runtime_dir)) == 6

    # Existing user data is never overwritten automatically (overwrite=False)
    add_student(
        student_id="STU999",
        full_name="Custom User Student",
        email="custom.user@example.edu",
        phone_number="+91-9800009999",
        course="BCA",
        semester=1,
        section="A",
        admission_date="2026-08-01",
        data_dir=runtime_dir,
    )
    skipped = load_sample_data(runtime_dir, overwrite=False)
    assert skipped == {}
    assert len(get_all_students(data_dir=runtime_dir)) == 7

    # Explicit overwrite=True resets runtime directory back to sample data
    reset = load_sample_data(runtime_dir, overwrite=True)
    assert len(reset) == 3
    assert len(get_all_students(data_dir=runtime_dir)) == 6

    # Guard against copying sample_data onto itself or exporting reports over sample_data
    with pytest.raises(DataStorageError):
        load_sample_data(sample_dir, sample_dir=sample_dir)
    with pytest.raises(ValidationError):
        export_report_to_csv([{"student_id": "STU001"}], sample_dir / "students.csv")

