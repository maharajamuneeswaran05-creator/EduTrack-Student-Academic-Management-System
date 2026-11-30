"""End-to-end backend integration tests across student, attendance, marks, analytics, and reports."""

from __future__ import annotations

from pathlib import Path

from backend.analytics import (
    get_at_risk_students,
    get_dashboard_statistics,
    get_subject_statistics,
    get_top_performers,
)
from backend.attendance import (
    calculate_attendance_percentage,
    get_attendance_shortage_students,
    record_attendance,
    update_attendance,
)
from backend.config import STUDENT_COLUMNS, STUDENT_DTYPES
from backend.marks import (
    add_marks,
    calculate_grade,
    calculate_percentage,
    get_semester_result_summary,
    update_marks,
)
from backend.student import (
    add_student,
    delete_student,
    get_all_students,
    get_student_by_id,
    search_students,
    update_student,
)
from utils.reports import (
    export_report_to_csv,
    format_student_report_text,
    generate_student_academic_report,
)
from utils.storage import backup_csv, restore_csv


def test_full_academic_lifecycle_and_dashboard_integration(temp_data_dir: Path) -> None:
    # 1. Register two students and verify search/update persistence
    add_student(
        student_id="STU101",
        full_name="Aarav Mehta",
        email="aarav.mehta@example.edu",
        phone_number="+91-9800001001",
        course="B.Tech Computer Science",
        semester=3,
        section="A",
        admission_date="2025-08-01",
        data_dir=temp_data_dir,
    )
    add_student(
        student_id="STU102",
        full_name="Sana Khan",
        email="sana.khan@example.edu",
        phone_number="+91-9800001002",
        course="B.Tech Computer Science",
        semester=3,
        section="A",
        admission_date="2025-08-01",
        data_dir=temp_data_dir,
    )
    update_student("STU102", {"section": "B"}, data_dir=temp_data_dir)
    assert get_student_by_id("STU102", data_dir=temp_data_dir)["section"] == "B"
    assert len(search_students("mehta", data_dir=temp_data_dir)) == 1

    # 2. Record and update attendance; verify percentage and shortage detection
    record_attendance("STU101", "2026-10-01", "Present", data_dir=temp_data_dir)
    record_attendance("STU101", "2026-10-02", "Present", data_dir=temp_data_dir)
    record_attendance("STU102", "2026-10-01", "Present", data_dir=temp_data_dir)
    record_attendance("STU102", "2026-10-02", "Present", data_dir=temp_data_dir)
    update_attendance("STU102", "2026-10-02", "Absent", remarks="Leave", data_dir=temp_data_dir)

    assert calculate_attendance_percentage("STU101", data_dir=temp_data_dir) == 100.0
    assert calculate_attendance_percentage("STU102", data_dir=temp_data_dir) == 50.0
    shortages = get_attendance_shortage_students(threshold=75.0, data_dir=temp_data_dir)
    assert [s["student_id"] for s in shortages] == ["STU102"]

    # 3. Record and update marks; verify percentage, grades, and semester results
    add_marks("STU101", "Python Programming", 88.0, data_dir=temp_data_dir)
    update_marks("STU101", "Python Programming", 94.0, data_dir=temp_data_dir)
    add_marks("STU101", "Python Lab", 46.0, data_dir=temp_data_dir)
    add_marks("STU102", "Python Programming", 52.0, data_dir=temp_data_dir)
    add_marks("STU102", "Python Lab", 18.0, data_dir=temp_data_dir)

    assert calculate_percentage(140.0, 150.0) == 93.33
    assert calculate_grade(93.33) == "A+"

    res_101 = get_semester_result_summary("STU101", data_dir=temp_data_dir)
    res_102 = get_semester_result_summary("STU102", data_dir=temp_data_dir)
    assert res_101["result_status"] == "Pass"
    assert res_101["grade"] == "A+"
    assert res_102["result_status"] == "Fail"
    assert res_102["failed_subjects"] == ["Python Lab"]

    # 4. Verify Phase 7 & Phase 8 analytics contract functions (including highest/lowest marks)
    dashboard = get_dashboard_statistics(data_dir=temp_data_dir)
    assert dashboard["total_students"] == 2
    assert dashboard["highest_marks_percentage"] == 93.33
    assert dashboard["lowest_marks_percentage"] == 46.67
    assert dashboard["average_marks_percentage"] == 70.0
    assert dashboard["pass_rate"] == 50.0
    assert dashboard["attendance_shortage_count"] == 1

    subject_stats = get_subject_statistics(data_dir=temp_data_dir)
    by_subj = {row["subject"]: row for row in subject_stats}
    assert by_subj["Python Programming"]["highest_marks"] == 94.0
    assert by_subj["Python Programming"]["lowest_marks"] == 52.0
    assert by_subj["Python Lab"]["highest_marks"] == 46.0
    assert by_subj["Python Lab"]["lowest_marks"] == 18.0

    top = get_top_performers(limit=2, data_dir=temp_data_dir)
    assert [row["student_id"] for row in top] == ["STU101", "STU102"]
    at_risk = get_at_risk_students(data_dir=temp_data_dir)
    assert [row["student_id"] for row in at_risk] == ["STU102"]

    # 5. Generate student academic report and safe CSV export
    report = generate_student_academic_report("STU101", data_dir=temp_data_dir)
    text_report = format_student_report_text(report)
    assert "Aarav Mehta" in text_report
    assert "93.33%" in text_report

    export_path = export_report_to_csv(shortages, temp_data_dir / "exports" / "shortages.csv")
    assert export_path.exists()

    # 6. Backup students.csv, cascade-delete STU102, then restore backup
    students_csv = temp_data_dir / "students.csv"
    bak = backup_csv(students_csv, backup_dir=temp_data_dir / "backups")
    assert delete_student("STU102", cascade=True, data_dir=temp_data_dir) is True
    assert len(get_all_students(data_dir=temp_data_dir)) == 1

    restore_csv(bak, students_csv, STUDENT_COLUMNS, dtypes=STUDENT_DTYPES)
    assert len(get_all_students(data_dir=temp_data_dir)) == 2
