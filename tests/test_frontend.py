"""Frontend unit, integration, and headless Streamlit AppTest tests for Member 2.

All tests inherit the autouse isolation fixture in ``tests/conftest.py``, which
redirects ``backend.config.DEFAULT_DATA_DIR`` to a temporary directory so real
``data/`` and ``sample_data/`` files are never modified.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from streamlit.testing.v1 import AppTest

import app as edutrack_app
from backend.attendance import calculate_attendance_percentage, get_student_attendance
from backend.config import DEFAULT_ATTENDANCE_THRESHOLD, PASS_PERCENTAGE
from backend.exceptions import (
    DataStorageError,
    DuplicateRecordError,
    EduTrackError,
    RecordNotFoundError,
    ValidationError,
)
from backend.marks import get_student_marks
from backend.student import add_student, get_all_students, get_student_by_id, student_exists
from frontend.charts import (
    plot_attendance_overview,
    plot_attendance_split,
    plot_attendance_vs_marks,
    plot_course_distribution,
    plot_grade_distribution,
    plot_student_subject_marks,
    plot_subject_performance,
)
from frontend.helpers import (
    GENERAL_ATTENDANCE_LABEL,
    PAGES,
    build_attendance_marks_comparison,
    build_dataframe,
    collect_all_attendance_records,
    collect_all_marks_records,
    compute_descriptive_correlation,
    format_attendance_remarks,
    format_backend_error,
    format_student_option,
)
from utils.storage import load_sample_data

APP_FILE = str(Path(__file__).resolve().parent.parent / "app.py")


def _new_app() -> AppTest:
    return AppTest.from_file(APP_FILE, default_timeout=20)


def test_frontend_imports_helpers_and_charts() -> None:
    """Verify frontend modules import cleanly and all helpers/chart builders behave properly."""
    assert callable(edutrack_app.main)
    assert len(PAGES) == 6

    # Error formatting never leaks tracebacks
    assert format_backend_error(ValidationError("Bad email", field="email")) == (
        "error",
        "Invalid email: Bad email",
    )
    assert format_backend_error(ValidationError("Generic issue")) == (
        "error",
        "Validation error: Generic issue",
    )
    assert format_backend_error(DuplicateRecordError("Already exists")) == ("warning", "Already exists")
    assert format_backend_error(RecordNotFoundError("Not found")) == ("warning", "Not found")
    assert format_backend_error(DataStorageError("Corrupt CSV"))[0] == "error"
    assert format_backend_error(EduTrackError("Domain failure")) == ("error", "Domain failure")
    sev, msg = format_backend_error(RuntimeError("internal secret traceback detail"))
    assert sev == "error"
    assert "internal secret traceback detail" not in msg

    # Remarks formatter respects General label, subject tagging, and 250-char limit
    assert format_attendance_remarks(GENERAL_ATTENDANCE_LABEL, "Medical leave") == "Medical leave"
    assert format_attendance_remarks("Python Programming", "") == "[Python Programming]"
    assert (
        format_attendance_remarks("Python Programming", "Lab assessment")
        == "[Python Programming] Lab assessment"
    )
    long_note = format_attendance_remarks("Mathematics", "x" * 300)
    assert len(long_note) == 250 and long_note.endswith("...")

    # Student option & DataFrame helpers
    sample_student = {
        "student_id": "STU001",
        "full_name": "Aarav Sharma",
        "course": "BCA",
        "semester": 3,
        "section": "A",
    }
    assert "STU001 — Aarav Sharma" in format_student_option(sample_student)
    empty_df = build_dataframe([], {"student_id": "Student ID"})
    assert list(empty_df.columns) == ["Student ID"] and empty_df.empty

    # Correlation edge cases & valid calculation
    assert compute_descriptive_correlation([]) is None
    assert (
        compute_descriptive_correlation(
            [{"attendance_percentage": 80.0, "marks_percentage": 80.0}]
        )
        is None
    )
    assert (
        compute_descriptive_correlation(
            [
                {"attendance_percentage": 80.0, "marks_percentage": 70.0},
                {"attendance_percentage": 80.0, "marks_percentage": 90.0},
            ]
        )
        is None
    )
    corr = compute_descriptive_correlation(
        [
            {"attendance_percentage": 60.0, "marks_percentage": 55.0},
            {"attendance_percentage": 90.0, "marks_percentage": 92.0},
        ]
    )
    assert corr == 1.0

    # All Matplotlib chart builders return valid Figure instances cleanly
    figs: list[Figure] = [
        plot_subject_performance(
            [{"subject": "Python Programming", "average_percentage": 85.0}],
            pass_percentage=PASS_PERCENTAGE,
        ),
        plot_attendance_overview(
            [
                {
                    "student_id": "STU001",
                    "full_name": "Aarav Sharma",
                    "total_classes": 6,
                    "attendance_percentage": 83.33,
                }
            ],
            threshold=DEFAULT_ATTENDANCE_THRESHOLD,
        ),
        plot_attendance_split(20, 5),
        plot_student_subject_marks(
            [{"subject": "Python Lab", "semester": 3, "percentage": 92.0, "grade": "A+"}]
        ),
        plot_grade_distribution({"A+": 2, "A": 1, "F": 1}),
        plot_course_distribution([{"course": "BCA", "semester": 3, "student_count": 4}]),
        plot_attendance_vs_marks(
            [{"student_id": "STU001", "attendance_percentage": 90.0, "marks_percentage": 88.0}]
        ),
    ]
    for fig in figs:
        assert isinstance(fig, Figure)
        plt.close(fig)


def test_app_empty_dataset_all_pages_render_without_error() -> None:
    """Every navigation page must render cleanly with zero exceptions on an empty dataset."""
    at = _new_app().run()
    assert not at.exception
    assert at.metric[0].value == "0"
    assert any("No student records found yet" in info.value for info in at.info)

    for page_name in PAGES:
        at.sidebar.radio(key="nav_page").set_value(page_name).run()
        assert not at.exception, f"Page '{page_name}' raised an exception on empty dataset: {at.exception}"


def test_app_load_sample_data_preserves_existing_records_and_populates_dashboard() -> None:
    """Clicking Load Sample Data seeds empty runtime storage once without overwriting existing data."""
    at = _new_app().run()
    assert not at.exception
    assert at.metric[0].value == "0"

    # First click seeds 6 synthetic students from sample_data/ into isolated DEFAULT_DATA_DIR
    at.sidebar.button(key="sidebar_load_sample_btn").click().run()
    assert not at.exception
    assert any("Loaded synthetic sample datasets" in s.value for s in at.success)
    assert at.metric[0].value == "6"
    assert at.metric[1].value == "30"
    assert at.metric[2].value == "76.67%"
    assert at.metric[4].value == "80.00%"

    # Add a custom student, then click Load Sample Data again: existing data MUST NOT be overwritten
    add_student(
        student_id="STU_KEEP_01",
        full_name="Keep This Student",
        email="keep.student@example.edu",
        phone_number="+91-9800001234",
        course="BCA",
        semester=2,
        section="A",
        admission_date="2026-08-01",
    )
    at.sidebar.button(key="sidebar_load_sample_btn").click().run()
    assert not at.exception
    assert any("Existing runtime data detected" in i.value for i in at.info)
    assert len(get_all_students()) == 7
    assert student_exists("STU_KEEP_01")


def test_app_all_pages_render_with_sample_data() -> None:
    """Navigate all 6 sections with sample data and verify metrics, tables, charts, and reports."""
    load_sample_data()
    students = get_all_students()
    assert len(collect_all_attendance_records(students)) == 30
    assert len(collect_all_marks_records(students)) == 18

    at = _new_app().run()
    assert not at.exception

    for page_name in PAGES:
        at.sidebar.radio(key="nav_page").set_value(page_name).run()
        assert not at.exception, f"Page '{page_name}' failed with sample data: {at.exception}"

    # Verify Reports & Exports page shows formatted report card text and CSV export controls
    assert any("EDUTRACK - STUDENT ACADEMIC REPORT" in block.value for block in at.code)


def test_app_student_crud_validation_and_confirmed_delete() -> None:
    """Verify Student Management Add, invalid input rejection, duplicate guard, Search, Update, and Delete."""
    at = _new_app().run()
    at.sidebar.radio(key="nav_page").set_value("Student Management").run()
    assert not at.exception

    # 1. Invalid submission (bad email) is rejected cleanly by backend ValidationError
    at.text_input(key="add_student_id").set_value("STU_UI_01")
    at.text_input(key="add_full_name").set_value("Nisha Verma")
    at.text_input(key="add_email").set_value("not-an-email")
    at.text_input(key="add_phone").set_value("+91-9876543210")
    at.text_input(key="add_course").set_value("BCA")
    at.number_input(key="add_semester").set_value(2)
    at.text_input(key="add_section").set_value("A")
    at.date_input(key="add_admission_date").set_value(date(2025, 8, 1))
    at.button(key="FormSubmitter:add_student_form-Register Student").click().run()
    assert not at.exception
    assert len(at.error) >= 1
    assert not student_exists("STU_UI_01")

    # 2. Valid submission persists student via backend
    at.text_input(key="add_email").set_value("nisha.verma@example.edu")
    at.button(key="FormSubmitter:add_student_form-Register Student").click().run()
    assert not at.exception
    assert any("Registered student Nisha Verma (STU_UI_01)" in s.value for s in at.success)
    created = get_student_by_id("STU_UI_01")
    assert created["email"] == "nisha.verma@example.edu"
    assert created["semester"] == 2

    # 3. Duplicate student ID triggers friendly DuplicateRecordError warning
    at.text_input(key="add_student_id").set_value("STU_UI_01")
    at.text_input(key="add_full_name").set_value("Nisha Verma")
    at.text_input(key="add_email").set_value("nisha.other@example.edu")
    at.text_input(key="add_phone").set_value("+91-9876543210")
    at.text_input(key="add_course").set_value("BCA")
    at.number_input(key="add_semester").set_value(2)
    at.text_input(key="add_section").set_value("A")
    at.date_input(key="add_admission_date").set_value(date(2025, 8, 1))
    at.button(key="FormSubmitter:add_student_form-Register Student").click().run()
    assert not at.exception
    assert any("already exists" in w.value for w in at.warning)

    # 4. Search student by name
    at.text_input(key="student_search_query").set_value("Nisha").run()
    assert not at.exception
    assert len(at.dataframe) >= 1
    assert len(at.dataframe[0].value) == 1

    # 5. Update student semester and section
    at.number_input(key="upd_sem_STU_UI_01").set_value(3)
    at.text_input(key="upd_sec_STU_UI_01").set_value("B")
    at.button(key="FormSubmitter:update_student_form_STU_UI_01-Save Changes").click().run()
    assert not at.exception
    updated = get_student_by_id("STU_UI_01")
    assert updated["semester"] == 3 and updated["section"] == "B"

    # 6. Delete requires explicit confirmation checkbox
    assert at.button(key="delete_student_button").disabled is True
    at.checkbox(key="delete_student_confirm").set_value(True).run()
    assert at.button(key="delete_student_button").disabled is False
    at.button(key="delete_student_button").click().run()
    assert not at.exception
    assert not student_exists("STU_UI_01")


def test_app_attendance_marks_analytics_and_reports_end_to_end() -> None:
    """Verify Attendance, Marks, Analytics, and Reports flows end-to-end through the Streamlit UI."""
    add_student(
        student_id="STU_UI_02",
        full_name="Kabir Sen",
        email="kabir.sen@example.edu",
        phone_number="+91-9876500112",
        course="B.Tech Computer Science",
        semester=3,
        section="A",
        admission_date="2025-08-01",
    )

    at = _new_app().run()

    # --- Attendance Management ---
    at.sidebar.radio(key="nav_page").set_value("Attendance Management").run()
    assert not at.exception

    at.selectbox(key="att_rec_subject").set_value("Python Programming").run()
    at.date_input(key="att_rec_date").set_value(date(2026, 10, 10))
    at.radio(key="att_rec_status").set_value("Present")
    at.text_input(key="att_rec_remarks").set_value("Lab session")
    at.button(key="FormSubmitter:record_attendance_form-Record Attendance").click().run()
    assert not at.exception
    assert any("Recorded Present for STU_UI_02" in s.value for s in at.success)

    att_records = get_student_attendance("STU_UI_02")
    assert len(att_records) == 1
    assert att_records[0]["remarks"] == "[Python Programming] Lab session"
    assert calculate_attendance_percentage("STU_UI_02") == 100.0

    # Duplicate same-date attendance returns friendly warning
    at.date_input(key="att_rec_date").set_value(date(2026, 10, 10))
    at.radio(key="att_rec_status").set_value("Absent")
    at.button(key="FormSubmitter:record_attendance_form-Record Attendance").click().run()
    assert not at.exception
    assert any("already exists" in w.value for w in at.warning)

    # Update attendance to Absent via Update form
    at.date_input(key="att_upd_date").set_value(date(2026, 10, 10))
    at.radio(key="att_upd_status").set_value("Absent")
    at.text_input(key="att_upd_remarks").set_value("Medical leave")
    at.button(key="FormSubmitter:update_attendance_form-Update Attendance").click().run()
    assert not at.exception
    assert calculate_attendance_percentage("STU_UI_02") == 0.0

    # --- Marks Management ---
    at.sidebar.radio(key="nav_page").set_value("Marks Management").run()
    assert not at.exception

    # Invalid marks (> max_marks) rejected cleanly by backend
    at.selectbox(key="marks_entry_subject").set_value("Python Programming").run()
    at.number_input(key="marks_obtained").set_value(150.0)
    at.button(key="FormSubmitter:marks_entry_form-Save Marks").click().run()
    assert not at.exception
    assert len(at.error) >= 1
    assert get_student_marks("STU_UI_02") == []

    # Valid marks saved and grade computed by backend
    at.number_input(key="marks_obtained").set_value(88.0)
    at.button(key="FormSubmitter:marks_entry_form-Save Marks").click().run()
    assert not at.exception
    assert any("Grade A" in s.value for s in at.success)
    marks = get_student_marks("STU_UI_02")
    assert len(marks) == 1 and marks[0]["marks_obtained"] == 88.0 and marks[0]["grade"] == "A"

    # Update marks to 93.0 (Grade A+)
    at.radio(key="marks_action").set_value("Update Existing Marks Record")
    at.number_input(key="marks_obtained").set_value(93.0)
    at.button(key="FormSubmitter:marks_entry_form-Save Marks").click().run()
    assert not at.exception
    marks_after = get_student_marks("STU_UI_02")
    assert marks_after[0]["marks_obtained"] == 93.0 and marks_after[0]["grade"] == "A+"

    # --- Academic Analytics ---
    at.sidebar.radio(key="nav_page").set_value("Academic Analytics").run()
    assert not at.exception
    assert at.metric[0].value == "1"
    assert at.metric[1].value == "93.00%"

    # --- Reports & Exports ---
    at.sidebar.radio(key="nav_page").set_value("Reports & Exports").run()
    assert not at.exception
    assert any("Kabir Sen" in block.value and "93.00%" in block.value for block in at.code)

    # Verify helper pairs attendance & marks cleanly
    from backend.attendance import get_attendance_summary
    from backend.marks import get_all_semester_results

    paired = build_attendance_marks_comparison(
        get_attendance_summary(),
        get_all_semester_results(),
    )
    assert len(paired) == 1 and paired[0]["student_id"] == "STU_UI_02"


def test_app_bulk_attendance_custom_marks_analytics_filters_and_exports() -> None:
    """Verify bulk roll-call, invalid date range, custom subject marks, analytics filters, and CSV safety."""
    load_sample_data()
    at = _new_app().run()
    assert not at.exception

    # Bulk daily roll-call records attendance for all 6 sample students
    at.sidebar.radio(key="nav_page").set_value("Attendance Management").run()
    at.date_input(key="bulk_att_date").set_value(date(2026, 10, 20))
    at.button(key="FormSubmitter:bulk_attendance_form-Save Bulk Attendance").click().run()
    assert not at.exception
    assert any("Saved 6 attendance entries for 2026-10-20" in s.value for s in at.success)

    # Invalid date range (start_date > end_date) shows friendly ValidationError instead of crashing
    at.checkbox(key="att_use_date_range").set_value(True).run()
    at.date_input(key="att_start_date").set_value(date(2026, 10, 25))
    at.date_input(key="att_end_date").set_value(date(2026, 10, 1)).run()
    assert not at.exception
    assert len(at.error) >= 1

    # Custom subject marks entry via Marks Management
    at.sidebar.radio(key="nav_page").set_value("Marks Management").run()
    at.selectbox(key="marks_entry_subject").set_value("Custom Subject...").run()
    at.text_input(key="marks_custom_subject").set_value("Cloud Computing")
    at.number_input(key="marks_custom_max").set_value(50.0)
    at.number_input(key="marks_obtained").set_value(45.0)
    at.button(key="FormSubmitter:marks_entry_form-Save Marks").click().run()
    assert not at.exception
    assert any("Cloud Computing" in s.value and "Grade A+" in s.value for s in at.success)

    # Academic Analytics course filter works cleanly
    at.sidebar.radio(key="nav_page").set_value("Academic Analytics").run()
    at.selectbox(key="analytics_course").set_value("BCA").run()
    assert not at.exception
    assert at.metric[0].value == "2"

    # Reports & Exports CSV helper neutralizes spreadsheet formula prefixes
    from utils.reports import report_rows_to_csv_string

    students_csv = report_rows_to_csv_string(get_all_students())
    assert "'+91-9800000101" in students_csv


def test_app_handles_corrupted_csv_gracefully(tmp_path: Path) -> None:
    """Corrupted runtime CSV renders friendly storage error banners and recovers cleanly after recovery."""
    import backend.config as config
    from utils.storage import recover_corrupted_csv

    corrupt_path = config.DEFAULT_DATA_DIR / config.STUDENTS_FILENAME
    corrupt_path.write_text("bad_col1,bad_col2\nfoo,bar\n", encoding="utf-8")

    at = _new_app().run()
    assert not at.exception
    assert any("Storage error" in err.value for err in at.error)

    # Recover corrupted CSV and confirm app resumes normally with zero errors
    recovered_df, backup_path = recover_corrupted_csv(
        corrupt_path, config.STUDENT_COLUMNS, dtypes=config.STUDENT_DTYPES
    )
    assert recovered_df.empty and backup_path is not None and backup_path.exists()

    at_recovered = _new_app().run()
    assert not at_recovered.exception
    assert len(at_recovered.error) == 0
    assert at_recovered.metric[0].value == "0"


def test_subject_attendance_persistence_repeated_submissions_and_missing_files() -> None:
    """Verify subject-wise attendance analysis, persistence across reloads, repeated submits, and missing CSV recovery."""
    import backend.config as config
    from backend.attendance import get_subject_attendance_summary, record_attendance

    # 1. Subject attendance summary on empty dataset
    assert get_subject_attendance_summary() == []

    # 2. Missing runtime CSVs are auto-created on app startup without error
    for fname in (config.STUDENTS_FILENAME, config.ATTENDANCE_FILENAME, config.MARKS_FILENAME):
        p = config.DEFAULT_DATA_DIR / fname
        if p.exists():
            p.unlink()

    at = _new_app().run()
    assert not at.exception
    for fname in (config.STUDENTS_FILENAME, config.ATTENDANCE_FILENAME, config.MARKS_FILENAME):
        assert (config.DEFAULT_DATA_DIR / fname).exists()

    # 3. Register student via UI, then repeat identical submission -> duplicate rejected cleanly
    at.sidebar.radio(key="nav_page").set_value("Student Management").run()
    at.text_input(key="add_student_id").set_value("STU_PERSIST_01")
    at.text_input(key="add_full_name").set_value("Meera Iyer")
    at.text_input(key="add_email").set_value("meera.iyer@example.edu")
    at.text_input(key="add_phone").set_value("+91-9800008877")
    at.text_input(key="add_course").set_value("B.Sc Data Science")
    at.number_input(key="add_semester").set_value(3)
    at.text_input(key="add_section").set_value("A")
    at.date_input(key="add_admission_date").set_value(date(2025, 8, 1))
    at.button(key="FormSubmitter:add_student_form-Register Student").click().run()
    assert not at.exception
    assert len(get_all_students()) == 1

    # Repeated submission of same form must warn and keep exact count = 1
    at.text_input(key="add_student_id").set_value("STU_PERSIST_01")
    at.text_input(key="add_full_name").set_value("Meera Iyer")
    at.text_input(key="add_email").set_value("meera.iyer@example.edu")
    at.text_input(key="add_phone").set_value("+91-9800008877")
    at.text_input(key="add_course").set_value("B.Sc Data Science")
    at.number_input(key="add_semester").set_value(3)
    at.text_input(key="add_section").set_value("A")
    at.date_input(key="add_admission_date").set_value(date(2025, 8, 1))
    at.button(key="FormSubmitter:add_student_form-Register Student").click().run()
    assert not at.exception
    assert any("already exists" in w.value for w in at.warning)
    assert len(get_all_students()) == 1

    # 4. Record tagged & untagged attendance and verify subject-wise summary
    record_attendance("STU_PERSIST_01", "2026-10-01", "Present", remarks="[Python Programming] Lecture")
    record_attendance("STU_PERSIST_01", "2026-10-02", "Absent", remarks="[Python Programming] Leave")
    record_attendance("STU_PERSIST_01", "2026-10-03", "Present", remarks="")
    subj_summary = get_subject_attendance_summary()
    by_subject = {row["subject"]: row for row in subj_summary}
    assert by_subject["Python Programming"]["total_records"] == 2
    assert by_subject["Python Programming"]["attendance_percentage"] == 50.0
    assert by_subject["General / Daily"]["total_records"] == 1
    assert by_subject["General / Daily"]["attendance_percentage"] == 100.0

    # 5. Add marks via UI, repeat identical submission -> duplicate rejected cleanly
    at.sidebar.radio(key="nav_page").set_value("Marks Management").run()
    at.selectbox(key="marks_entry_subject").set_value("Python Programming").run()
    at.number_input(key="marks_obtained").set_value(90.0)
    at.button(key="FormSubmitter:marks_entry_form-Save Marks").click().run()
    assert not at.exception
    assert len(get_student_marks("STU_PERSIST_01")) == 1

    at.number_input(key="marks_obtained").set_value(90.0)
    at.button(key="FormSubmitter:marks_entry_form-Save Marks").click().run()
    assert not at.exception
    assert any("already exist" in w.value for w in at.warning)
    assert len(get_student_marks("STU_PERSIST_01")) == 1

    # 6. Fresh AppTest instance reloads all persisted records cleanly from CSV disk
    at_fresh = _new_app().run()
    assert not at_fresh.exception
    assert at_fresh.metric[0].value == "1"
    assert at_fresh.metric[1].value == "3"
    assert at_fresh.metric[2].value == "66.67%"
    assert at_fresh.metric[3].value == "90.00%"
    assert at_fresh.metric[4].value == "100.00%"


def test_pro_design_system_components_trend_and_quick_navigation() -> None:
    """Verify EduTrack Pro reusable components, HTML escaping, attendance trend, recent activity, and quick nav."""
    from frontend.charts import plot_attendance_trend
    from frontend.components import PAGE_ICONS, grade_tone, status_badge_html
    from frontend.helpers import build_attendance_trend, build_recent_activity
    import frontend.theme as theme

    assert set(PAGE_ICONS.keys()) == set(PAGES)
    assert callable(theme.inject_pro_theme)
    assert grade_tone("A+") == "success"
    assert grade_tone("B") == "info"
    assert grade_tone("C") == "warning"
    assert grade_tone("F") == "danger"
    assert grade_tone("N/A") == "neutral"

    # HTML escaping inside status badges prevents injection
    badge_html = status_badge_html("<script>alert(1)</script>", "info")
    assert "<script>" not in badge_html and "&lt;script&gt;" in badge_html

    # Real attendance trend & recent activity helpers
    load_sample_data()
    students = get_all_students()
    all_att = collect_all_attendance_records(students)
    trend = build_attendance_trend(all_att)
    assert len(trend) == 6
    assert trend[0]["date"] < trend[-1]["date"]

    fig_trend = plot_attendance_trend(trend, threshold=DEFAULT_ATTENDANCE_THRESHOLD)
    assert isinstance(fig_trend, Figure)
    plt.close(fig_trend)

    activity = build_recent_activity(students, all_att, limit=5)
    assert len(activity) == 5
    assert activity[0]["date"] >= activity[-1]["date"]

    # Dashboard quick-navigation buttons smoothly route without StreamlitAPIException
    at = _new_app().run()
    assert not at.exception
    at.button(key="dash_quick_students").click().run()
    assert not at.exception
    assert at.sidebar.radio(key="nav_page").value == "Student Management"

    at.sidebar.radio(key="nav_page").set_value("Dashboard").run()
    at.button(key="dash_quick_reports").click().run()
    assert not at.exception
    assert at.sidebar.radio(key="nav_page").value == "Reports & Exports"

