"""Independent local verification script for Member 1's EduTrack backend.

Executes runtime environment checks, module import checks (confirming zero
Streamlit dependency), and a 12-step end-to-end functional workflow inside an
isolated temporary directory without touching ``data/*.csv``.

Run from Windows Command Prompt (cmd.exe):
    cd /d D:\\Edutrack
    python verify_backend.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main() -> int:
    print("=== 1. Runtime Environment ===")
    print(f"Python executable : {sys.executable}")
    print(f"Python version    : {sys.version.split()[0]}")

    import numpy as np
    import pandas as pd
    import pytest

    print(f"pandas            : {pd.__version__}")
    print(f"numpy             : {np.__version__}")
    print(f"pytest            : {pytest.__version__}")

    print("\n=== 2. Backend Import Verification ===")
    from backend.analytics import (
        get_at_risk_students,
        get_class_overview,
        get_course_distribution,
        get_dashboard_statistics,
        get_subject_performance_summary,
        get_subject_statistics,
        get_top_performers,
    )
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
    from backend.config import (
        ATTENDANCE_COLUMNS,
        ATTENDANCE_DTYPES,
        MARKS_COLUMNS,
        MARKS_DTYPES,
        SAMPLE_DATA_DIR,
        STUDENT_COLUMNS,
        STUDENT_DTYPES,
    )
    from backend.exceptions import (
        DataStorageError,
        DuplicateRecordError,
        EduTrackError,
        RecordNotFoundError,
        ValidationError,
    )
    from backend.marks import (
        add_marks,
        calculate_grade,
        calculate_percentage,
        calculate_student_percentage,
        calculate_total_marks,
        get_all_semester_results,
        get_semester_result_summary,
        get_student_marks,
        update_marks,
    )
    from backend.student import (
        add_student,
        delete_student,
        get_all_students,
        get_student_by_id,
        search_students,
        student_exists,
        update_student,
    )
    from utils.reports import (
        export_report_to_csv,
        format_student_report_text,
        generate_student_academic_report,
        report_rows_to_csv_string,
    )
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

    assert "streamlit" not in sys.modules, "Backend unexpectedly imported streamlit!"
    assert len(get_all_students(data_dir=SAMPLE_DATA_DIR)) == 6, "Sample dataset check failed!"
    print("ALL BACKEND IMPORTS SUCCESSFUL (streamlit not imported; sample_data verified)")

    print("\n=== 3. Independent 12-Step Functional Workflow (Isolated Temp Dir) ===")
    temp_path_ref: Path | None = None
    with tempfile.TemporaryDirectory(prefix="edutrack_verify_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        temp_path_ref = tmp_dir

        # 1. Register synthetic student
        created = add_student(
            student_id="STU_E2E_01",
            full_name="Vikram Desai",
            email="vikram.desai@example.edu",
            phone_number="+91-9800009901",
            course="B.Tech Computer Science",
            semester=3,
            section="A",
            admission_date="2025-08-01",
            data_dir=tmp_dir,
        )
        assert created["student_id"] == "STU_E2E_01"

        # 2. Retrieve student
        fetched = get_student_by_id("STU_E2E_01", data_dir=tmp_dir)
        assert fetched["full_name"] == "Vikram Desai"

        # 3. Update student details
        updated = update_student("STU_E2E_01", {"semester": 4, "section": "B"}, data_dir=tmp_dir)
        assert updated["semester"] == 4 and updated["section"] == "B"

        # 4. Record attendance
        record_attendance("STU_E2E_01", "2026-10-01", "Present", data_dir=tmp_dir)
        record_attendance("STU_E2E_01", "2026-10-02", "Present", data_dir=tmp_dir)
        record_attendance("STU_E2E_01", "2026-10-03", "Absent", remarks="Medical", data_dir=tmp_dir)
        record_attendance("STU_E2E_01", "2026-10-04", "Present", data_dir=tmp_dir)

        # 5. Calculate attendance percentage (3/4 = 75.0%)
        att_pct = calculate_attendance_percentage("STU_E2E_01", data_dir=tmp_dir)
        assert att_pct == 75.0, f"Expected 75.0, got {att_pct}"

        # 6. Add subject marks (defaults to student's updated semester=4)
        add_marks("STU_E2E_01", "Python Programming", 86.0, data_dir=tmp_dir)
        add_marks("STU_E2E_01", "Python Lab", 44.0, data_dir=tmp_dir)

        # 7. Calculate percentage and grade (130 / 150 = 86.67% -> A)
        pct = calculate_student_percentage("STU_E2E_01", semester=4, data_dir=tmp_dir)
        grade = calculate_grade(pct)
        assert pct == 86.67 and grade == "A", f"Expected 86.67/A, got {pct}/{grade}"

        # 8. Generate academic analytics
        stats = get_dashboard_statistics(data_dir=tmp_dir)
        subj_stats = get_subject_statistics(data_dir=tmp_dir)
        top = get_top_performers(limit=5, data_dir=tmp_dir)
        assert stats["total_students"] == 1
        assert stats["highest_marks_percentage"] == 86.67
        assert stats["pass_rate"] == 100.0
        assert len(subj_stats) == 2
        assert len(top) == 1 and top[0]["student_id"] == "STU_E2E_01"

        # 9. Generate student report
        report = generate_student_academic_report("STU_E2E_01", data_dir=tmp_dir)
        text_report = format_student_report_text(report)
        assert report["standing"]["attendance_status"] == "Satisfactory"
        assert report["standing"]["academic_status"] == "Pass"
        assert "Vikram Desai" in text_report and "86.67%" in text_report

        # 10. Reload saved CSV files directly from disk and confirm persistence
        reloaded_students = read_csv_safe(
            tmp_dir / "students.csv", STUDENT_COLUMNS, dtypes=STUDENT_DTYPES, auto_create=False
        )
        reloaded_attendance = read_csv_safe(
            tmp_dir / "attendance.csv", ATTENDANCE_COLUMNS, dtypes=ATTENDANCE_DTYPES, auto_create=False
        )
        reloaded_marks = read_csv_safe(
            tmp_dir / "marks.csv", MARKS_COLUMNS, dtypes=MARKS_DTYPES, auto_create=False
        )
        assert len(reloaded_students) == 1
        assert len(reloaded_attendance) == 4
        assert len(reloaded_marks) == 2

        # 11. Delete test student and cascade-delete associated records
        assert delete_student("STU_E2E_01", cascade=True, data_dir=tmp_dir) is True

        # 12. Confirm cleanup in persisted CSVs
        assert len(get_all_students(data_dir=tmp_dir)) == 0
        assert read_csv_safe(tmp_dir / "attendance.csv", ATTENDANCE_COLUMNS, auto_create=False).empty
        assert read_csv_safe(tmp_dir / "marks.csv", MARKS_COLUMNS, auto_create=False).empty

    assert temp_path_ref is not None and not temp_path_ref.exists()
    print("ALL 12 END-TO-END FUNCTIONAL WORKFLOW STEPS PASSED & CLEANED UP")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
