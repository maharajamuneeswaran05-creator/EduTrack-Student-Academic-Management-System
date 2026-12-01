"""Modular page renderers for the EduTrack Pro Streamlit application.

All validations, calculations, CSV persistence, analytics, and report exports
delegate directly to Member 1's backend modules.
"""

from __future__ import annotations

from datetime import date
import html
from pathlib import Path
from typing import Any

import streamlit as st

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
    get_subject_attendance_summary,
    record_attendance,
    record_bulk_attendance,
    update_attendance,
)
from backend.config import (
    DEFAULT_MAX_MARKS,
    MAX_SEMESTER,
    MIN_SEMESTER,
    PASS_PERCENTAGE,
    STUDENT_COLUMNS,
    VALID_ATTENDANCE_STATUSES,
    get_subject_max_marks,
)
from backend.marks import (
    add_marks,
    calculate_grade,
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
    update_student,
)
from frontend.charts import (
    plot_attendance_overview,
    plot_attendance_split,
    plot_attendance_trend,
    plot_attendance_vs_marks,
    plot_course_distribution,
    plot_grade_distribution,
    plot_student_subject_marks,
    plot_subject_performance,
)
from frontend.components import (
    grade_tone,
    render_chart_card,
    render_data_table,
    render_empty_state,
    render_kpi_row,
    render_page_header,
    render_section_header,
    render_status_badges,
    render_warning_alert,
    request_navigation,
    status_badge_html,
)
from frontend.helpers import (
    CUSTOM_SUBJECT_LABEL,
    build_attendance_marks_comparison,
    build_attendance_trend,
    build_dataframe,
    build_recent_activity,
    collect_all_attendance_records,
    collect_all_marks_records,
    compute_descriptive_correlation,
    display_backend_error,
    format_attendance_remarks,
    format_student_option,
    get_subject_choices,
)
from utils.reports import (
    format_student_report_text,
    generate_student_academic_report,
    report_rows_to_csv_string,
)

_STUDENT_LABELS = {
    "student_id": "Student ID",
    "full_name": "Full Name",
    "email": "Email",
    "phone_number": "Phone Number",
    "course": "Course",
    "semester": "Semester",
    "section": "Section",
    "admission_date": "Admission Date",
}


def _set_flash(level: str, message: str) -> None:
    st.session_state["flash_message"] = (level, message)


def _safe_parse_date(iso_date: str) -> date:
    try:
        return date.fromisoformat(iso_date)
    except (TypeError, ValueError):
        return date.today()


# ---------------------------------------------------------------------------
# A. Dashboard
# ---------------------------------------------------------------------------
def render_dashboard(threshold: float, *, data_dir: str | Path | None = None) -> None:
    """Render the EduTrack Pro executive Dashboard landing page."""
    render_page_header(
        "Welcome to EduTrack Pro",
        "Monitor enrolled students, daily attendance trends, academic performance, and intervention alerts from live CSV records.",
        eyebrow="EXECUTIVE ACADEMIC OVERVIEW",
        show_date=True,
    )

    # Quick navigation actions
    qa1, qa2, qa3, qa4 = st.columns(4)
    if qa1.button("👥 Manage Students", width="stretch", key="dash_quick_students"):
        request_navigation("Student Management")
    if qa2.button("📅 Mark Attendance", width="stretch", key="dash_quick_attendance"):
        request_navigation("Attendance Management")
    if qa3.button("📝 Enter Marks", width="stretch", key="dash_quick_marks"):
        request_navigation("Marks Management")
    if qa4.button("📄 Reports & Exports", width="stretch", key="dash_quick_reports"):
        request_navigation("Reports & Exports")

    students = get_all_students(data_dir=data_dir)
    stats = get_dashboard_statistics(attendance_threshold=threshold, data_dir=data_dir)
    att_summary = get_attendance_summary(threshold=threshold, data_dir=data_dir)
    top_performers = get_top_performers(limit=5, data_dir=data_dir)
    shortages = get_attendance_shortage_students(threshold=threshold, data_dir=data_dir)
    at_risk = get_at_risk_students(attendance_threshold=threshold, data_dir=data_dir)
    subject_stats = get_subject_statistics(data_dir=data_dir)
    course_dist = get_course_distribution(data_dir=data_dir)
    all_attendance = collect_all_attendance_records(students, data_dir=data_dir)
    att_trend = build_attendance_trend(all_attendance)
    recent_activity = build_recent_activity(students, all_attendance, limit=8)

    render_kpi_row(
        [
            {
                "label": "Registered Students",
                "value": stats["total_students"],
                "help": "Total students currently stored in students.csv.",
            },
            {
                "label": "Attendance Records",
                "value": att_summary["total_records"],
                "help": "Total Present and Absent entries logged across all dates.",
            },
            {
                "label": "Avg. Attendance",
                "value": f"{stats['average_attendance_percentage']:.2f}%",
                "help": f"Mean attendance across students with recorded classes (threshold {threshold:.0f}%).",
            },
            {
                "label": "Avg. Academic Score",
                "value": f"{stats['average_marks_percentage']:.2f}%",
                "help": "Mean overall semester percentage across graded students.",
            },
            {
                "label": "Pass Rate",
                "value": f"{stats['pass_rate']:.2f}%",
                "help": "Percentage of graded students meeting passing criteria.",
            },
        ]
    )

    if stats["total_students"] == 0:
        st.info(
            "No student records found yet. Register your first student in **Student Management** "
            "or click **Load Sample Data** in the sidebar to explore EduTrack Pro with synthetic demonstration records."
        )
        return

    if shortages or at_risk:
        render_warning_alert(
            "Academic Attention Summary",
            f"{len(shortages)} student(s) currently below the {threshold:.1f}% attendance threshold and "
            f"{len(at_risk)} student(s) flagged for academic or attendance intervention.",
        )

    # Row 1 Visualizations: Attendance Trend & Subject Performance
    c_left, c_right = st.columns(2)
    with c_left:
        if att_trend:
            render_chart_card(
                "Attendance Trend",
                plot_attendance_trend(att_trend, threshold=threshold),
                subtitle="Daily present-rate progression across recorded class dates.",
                badge=(f"{len(att_trend)} date(s)", "info"),
            )
        else:
            with st.container(border=True):
                render_section_header("Attendance Trend")
                render_empty_state(
                    "No attendance dates logged yet",
                    "Record daily attendance in Attendance Management to generate trend insights.",
                )

    with c_right:
        if subject_stats:
            render_chart_card(
                "Subject-wise Performance",
                plot_subject_performance(subject_stats, pass_percentage=PASS_PERCENTAGE),
                subtitle="Mean percentage scored per subject across enrolled cohorts.",
                badge=(f"{len(subject_stats)} subject(s)", "violet"),
            )
        else:
            with st.container(border=True):
                render_section_header("Subject-wise Performance")
                render_empty_state(
                    "No examination marks recorded yet",
                    "Enter subject scores in Marks Management to compare subject averages.",
                )

    # Row 2 Visualizations: Enrollment Overview & Student Attendance Overview
    e_left, e_right = st.columns(2)
    with e_left:
        if course_dist:
            render_chart_card(
                "Student Enrollment Overview",
                plot_course_distribution(course_dist),
                subtitle="Distribution of registered students by course and semester.",
                badge=(f"{stats['courses_count']} course(s)", "info"),
            )
        else:
            with st.container(border=True):
                render_section_header("Student Enrollment Overview")
                render_empty_state("No enrollment distribution", "Register students to populate course breakdown.")

    with e_right:
        recorded_students = [s for s in att_summary["students"] if s["total_classes"] > 0]
        if recorded_students:
            render_chart_card(
                "Student Attendance Overview",
                plot_attendance_overview(recorded_students, threshold=threshold),
                subtitle=f"Individual attendance percentages vs. {threshold:.0f}% threshold.",
                badge=(f"{len(shortages)} shortage(s)", "danger" if shortages else "success"),
            )
        else:
            with st.container(border=True):
                render_section_header("Student Attendance Overview")
                render_empty_state("No attendance records yet", "Log attendance entries to monitor individual standing.")

    # Actionable Insights & Real Recent Activity Tabs
    tab_top, tab_shortage, tab_risk, tab_activity = st.tabs(
        [
            f"🏆 Top Performers ({len(top_performers)})",
            f"⚠️ Low Attendance ({len(shortages)})",
            f"🎯 Needs Attention ({len(at_risk)})",
            f"🕒 Recent Activity ({len(recent_activity)})",
        ]
    )

    with tab_top:
        render_data_table(
            top_performers,
            {
                "rank": "Rank",
                "student_id": "Student ID",
                "full_name": "Full Name",
                "course": "Course",
                "semester": "Semester",
                "total_marks_obtained": "Obtained",
                "total_max_marks": "Max Marks",
                "percentage": "Percentage (%)",
                "grade": "Grade",
                "result_status": "Status",
            },
            empty_title="No graded students yet",
            empty_message="Add examination marks to populate the Top Performers leaderboard.",
        )

    with tab_shortage:
        if shortages:
            render_data_table(
                shortages,
                {
                    "student_id": "Student ID",
                    "full_name": "Full Name",
                    "course": "Course",
                    "semester": "Semester",
                    "present_classes": "Present",
                    "total_classes": "Total Classes",
                    "attendance_percentage": "Attendance (%)",
                    "shortfall": "Shortfall (%)",
                },
            )
        else:
            st.success(f"No students are currently below the {threshold:.1f}% attendance threshold.")

    with tab_risk:
        if at_risk:
            risk_rows = [{**item, "reasons_text": "; ".join(item["risk_reasons"])} for item in at_risk]
            render_data_table(
                risk_rows,
                {
                    "student_id": "Student ID",
                    "full_name": "Full Name",
                    "course": "Course",
                    "semester": "Semester",
                    "attendance_percentage": "Attendance (%)",
                    "marks_percentage": "Marks (%)",
                    "grade": "Grade",
                    "reasons_text": "Attention Reasons",
                },
            )
        else:
            st.success("No students are currently flagged for academic or attendance intervention.")

    with tab_activity:
        if recent_activity:
            with st.container(border=True):
                render_section_header(
                    "Recent Recorded Activity",
                    "Derived strictly from persisted attendance dates and student admission dates.",
                )
                rows_html = []
                for ev in recent_activity:
                    badge = status_badge_html(ev["category"], ev["tone"])
                    rows_html.append(
                        f'<div class="et-activity-item">'
                        f'<div class="et-activity-main">{badge} &nbsp;{html.escape(ev["summary"])}</div>'
                        f'<div class="et-activity-date">{html.escape(ev["date"])}</div>'
                        f"</div>"
                    )
                st.markdown("".join(rows_html), unsafe_allow_html=True)
        else:
            render_empty_state("No recorded activity yet", "Activity entries appear once students or attendance are recorded.")


# ---------------------------------------------------------------------------
# B. Student Management
# ---------------------------------------------------------------------------
def render_student_management(*, data_dir: str | Path | None = None) -> None:
    """Render Student Directory, Profile Detail View, Add, Update, and Confirmed Delete."""
    all_students = get_all_students(data_dir=data_dir)
    courses = sorted({s["course"] for s in all_students})
    semesters = sorted({s["semester"] for s in all_students})
    sections = sorted({s["section"] for s in all_students})

    render_page_header(
        "Student Management",
        "Register new students, search and filter the directory, inspect profiles, edit records, and manage deletions safely.",
        eyebrow="STUDENT DIRECTORY & CRUD",
        badge_text=f"{len(all_students)} Registered",
    )

    if all_students:
        render_status_badges(
            [
                (f"Total Students: {len(all_students)}", "info"),
                (f"Courses: {len(courses)}", "violet"),
                (f"Sections: {len(sections)}", "neutral"),
            ]
        )

    tab_dir, tab_add, tab_update, tab_delete = st.tabs(
        ["📋 Directory & Profiles", "➕ Add Student", "✏️ Edit Student", "🗑️ Delete Student"]
    )

    with tab_dir:
        with st.container(border=True):
            render_section_header("Search & Filter Directory")
            search_col, sort_col = st.columns([3, 1])
            query = search_col.text_input(
                "Search by Student ID or Full Name",
                placeholder="e.g., STU2026001 or Aarav",
                key="student_search_query",
            )
            sort_by = sort_col.selectbox(
                "Sort By",
                options=list(STUDENT_COLUMNS),
                index=0,
                key="student_sort_by",
            )

            f1, f2, f3 = st.columns(3)
            course_filter = f1.selectbox("Filter by Course", ["All"] + courses, key="student_filter_course")
            sem_filter = f2.selectbox(
                "Filter by Semester",
                ["All"] + [str(sem) for sem in semesters],
                key="student_filter_semester",
            )
            sec_filter = f3.selectbox("Filter by Section", ["All"] + sections, key="student_filter_section")

        try:
            if query.strip():
                records = search_students(query, data_dir=data_dir)
                if course_filter != "All":
                    records = [r for r in records if r["course"].lower() == course_filter.lower()]
                if sem_filter != "All":
                    records = [r for r in records if r["semester"] == int(sem_filter)]
                if sec_filter != "All":
                    records = [r for r in records if r["section"].upper() == sec_filter.upper()]
                records.sort(key=lambda r: r[sort_by])
            else:
                records = get_all_students(
                    course=None if course_filter == "All" else course_filter,
                    semester=None if sem_filter == "All" else int(sem_filter),
                    section=None if sec_filter == "All" else sec_filter,
                    sort_by=sort_by,
                    data_dir=data_dir,
                )

            st.caption(f"Showing **{len(records)}** of **{len(all_students)}** registered student(s).")
            if records:
                st.dataframe(build_dataframe(records, _STUDENT_LABELS), width="stretch", hide_index=True)

                with st.container(border=True):
                    render_section_header(
                        "Student Detail View",
                        "Inspect complete contact information, attendance standing, and semester results.",
                    )
                    profile_options = {format_student_option(r): r["student_id"] for r in records}
                    prof_label = st.selectbox(
                        "Select Student Profile",
                        list(profile_options.keys()),
                        key="student_profile_select",
                    )
                    prof_id = profile_options[prof_label]
                    profile = get_student_by_id(prof_id, data_dir=data_dir)
                    prof_att = get_attendance_summary(prof_id, data_dir=data_dir)
                    prof_acad = get_semester_result_summary(prof_id, data_dir=data_dir)

                    att_tone = (
                        "neutral"
                        if prof_att["total_classes"] == 0
                        else ("danger" if prof_att["below_threshold"] else "success")
                    )
                    att_label = (
                        "Attendance: No Records"
                        if prof_att["total_classes"] == 0
                        else f"Attendance: {prof_att['attendance_percentage']:.2f}%"
                    )
                    acad_tone = (
                        "success"
                        if prof_acad["result_status"] == "Pass"
                        else ("danger" if prof_acad["result_status"] == "Fail" else "neutral")
                    )
                    render_status_badges(
                        [
                            (f"ID: {profile['student_id']}", "info"),
                            (f"{profile['course']} • Sem {profile['semester']}-{profile['section']}", "violet"),
                            (att_label, att_tone),
                            (f"Grade: {prof_acad['grade']} ({prof_acad['result_status']})", acad_tone),
                        ]
                    )

                    p1, p2, p3 = st.columns(3)
                    p1.markdown(f"**Full Name:** {profile['full_name']}")
                    p1.markdown(f"**Admission Date:** {profile['admission_date']}")
                    p2.markdown(f"**Email:** {profile['email']}")
                    p2.markdown(f"**Phone:** {profile['phone_number']}")
                    p3.markdown(
                        f"**Classes Attended:** {prof_att['present_classes']} / {prof_att['total_classes']}"
                    )
                    p3.markdown(
                        f"**Semester Score:** {prof_acad['percentage']:.2f}% "
                        f"({prof_acad['total_marks_obtained']:.1f}/{prof_acad['total_max_marks']:.1f})"
                    )
            else:
                render_empty_state(
                    "No matching students",
                    "Adjust your search query or filters, or register a new student in the Add Student tab.",
                )
        except Exception as exc:
            display_backend_error(exc)

    with tab_add:
        with st.container(border=True):
            render_section_header(
                "Register New Student",
                "All fields are validated by backend regex and uniqueness rules before persisting to students.csv.",
            )
            with st.form("add_student_form", clear_on_submit=False):
                c1, c2 = st.columns(2)
                student_id = c1.text_input(
                    "Student ID *",
                    placeholder="e.g., STU2026010",
                    help="3-20 alphanumeric characters (hyphens and underscores allowed).",
                    key="add_student_id",
                )
                full_name = c2.text_input(
                    "Full Name *",
                    placeholder="e.g., Riya Sen",
                    key="add_full_name",
                )
                email = c1.text_input(
                    "Email Address *",
                    placeholder="e.g., riya.sen@example.edu",
                    key="add_email",
                )
                phone_number = c2.text_input(
                    "Phone Number *",
                    placeholder="e.g., +91-9800000110",
                    help="10-15 digits; optional '+', spaces, hyphens, or parentheses.",
                    key="add_phone",
                )
                course = c1.text_input(
                    "Course *",
                    placeholder="e.g., B.Tech Computer Science",
                    key="add_course",
                )
                semester = c2.number_input(
                    "Semester *",
                    min_value=MIN_SEMESTER,
                    max_value=MAX_SEMESTER,
                    value=1,
                    step=1,
                    key="add_semester",
                )
                section = c1.text_input(
                    "Section *",
                    placeholder="e.g., A",
                    key="add_section",
                )
                admission_date = c2.date_input(
                    "Admission Date *",
                    value=date.today(),
                    key="add_admission_date",
                )

                submitted = st.form_submit_button("Register Student", type="primary", width="stretch")
                if submitted:
                    try:
                        created = add_student(
                            student_id=student_id,
                            full_name=full_name,
                            email=email,
                            phone_number=phone_number,
                            course=course,
                            semester=int(semester),
                            section=section,
                            admission_date=admission_date,
                            data_dir=data_dir,
                        )
                        _set_flash(
                            "success",
                            f"Registered student {created['full_name']} ({created['student_id']}).",
                        )
                        st.rerun()
                    except Exception as exc:
                        display_backend_error(exc)

    with tab_update:
        with st.container(border=True):
            render_section_header(
                "Edit Student Information",
                "Update profile details while keeping Student ID immutable.",
            )
            if not all_students:
                render_empty_state("No students registered", "Add a student first to enable profile editing.")
            else:
                options = {format_student_option(s): s["student_id"] for s in all_students}
                selected_label = st.selectbox(
                    "Select Student to Update",
                    list(options.keys()),
                    key="update_student_select",
                )
                selected_id = options[selected_label]
                try:
                    current = get_student_by_id(selected_id, data_dir=data_dir)
                    render_status_badges([(f"Immutable ID: {current['student_id']}", "info")])
                    with st.form(f"update_student_form_{selected_id}"):
                        c1, c2 = st.columns(2)
                        u_name = c1.text_input("Full Name", value=current["full_name"], key=f"upd_name_{selected_id}")
                        u_email = c2.text_input("Email Address", value=current["email"], key=f"upd_email_{selected_id}")
                        u_phone = c1.text_input("Phone Number", value=current["phone_number"], key=f"upd_phone_{selected_id}")
                        u_course = c2.text_input("Course", value=current["course"], key=f"upd_course_{selected_id}")
                        u_sem = c1.number_input(
                            "Semester",
                            min_value=MIN_SEMESTER,
                            max_value=MAX_SEMESTER,
                            value=int(current["semester"]),
                            step=1,
                            key=f"upd_sem_{selected_id}",
                        )
                        u_sec = c2.text_input("Section", value=current["section"], key=f"upd_sec_{selected_id}")
                        u_date = c1.date_input(
                            "Admission Date",
                            value=_safe_parse_date(current["admission_date"]),
                            key=f"upd_date_{selected_id}",
                        )
                        save_btn = st.form_submit_button("Save Changes", type="primary", width="stretch")
                        if save_btn:
                            updates = {
                                "full_name": u_name,
                                "email": u_email,
                                "phone_number": u_phone,
                                "course": u_course,
                                "semester": int(u_sem),
                                "section": u_sec,
                                "admission_date": u_date,
                            }
                            try:
                                updated = update_student(selected_id, updates, data_dir=data_dir)
                                _set_flash(
                                    "success",
                                    f"Updated student {updated['full_name']} ({updated['student_id']}).",
                                )
                                st.rerun()
                            except Exception as exc:
                                display_backend_error(exc)
                except Exception as exc:
                    display_backend_error(exc)

    with tab_delete:
        with st.container(border=True):
            render_section_header(
                "Delete Student Record",
                "Destructive action protected by explicit confirmation and safe cascade removal.",
            )
            if not all_students:
                render_empty_state("No students to delete", "Student directory is currently empty.")
            else:
                del_options = {format_student_option(s): s["student_id"] for s in all_students}
                del_label = st.selectbox(
                    "Select Student to Delete",
                    list(del_options.keys()),
                    key="delete_student_select",
                )
                del_id = del_options[del_label]
                try:
                    target = get_student_by_id(del_id, data_dir=data_dir)
                    render_warning_alert(
                        f"Permanent Removal: {target['full_name']} ({target['student_id']})",
                        f"Course: {target['course']} | Semester {target['semester']}-{target['section']} | "
                        f"Email: {target['email']}. This action cannot be undone.",
                        danger=True,
                    )
                    cascade = st.checkbox(
                        "Also delete linked attendance and marks records (recommended)",
                        value=True,
                        key="delete_student_cascade",
                    )
                    confirm = st.checkbox(
                        f"I confirm I want to permanently delete {target['student_id']}",
                        value=False,
                        key="delete_student_confirm",
                    )
                    if st.button(
                        "Delete Student Permanently",
                        type="primary",
                        disabled=not confirm,
                        key="delete_student_button",
                    ):
                        try:
                            delete_student(del_id, cascade=cascade, data_dir=data_dir)
                            _set_flash("success", f"Deleted student record '{del_id}' (cascade={cascade}).")
                            st.rerun()
                        except Exception as exc:
                            display_backend_error(exc)
                except Exception as exc:
                    display_backend_error(exc)


# ---------------------------------------------------------------------------
# C. Attendance Management
# ---------------------------------------------------------------------------
def render_attendance_management(threshold: float, *, data_dir: str | Path | None = None) -> None:
    """Render Attendance Summary Cards, Recording, Bulk Roll Call, History, Shortages, and Charts."""
    render_page_header(
        "Attendance Management",
        "Record daily or bulk attendance, track percentages with threshold indicators, and resolve low-attendance shortages.",
        eyebrow="DAILY & SUBJECT-TAGGED ATTENDANCE",
        badge_text=f"Threshold: {threshold:.0f}%",
    )

    students = get_all_students(data_dir=data_dir)
    if not students:
        render_empty_state(
            "No registered students yet",
            "Register students in Student Management or click Load Sample Data in the sidebar before recording attendance.",
        )
        return

    summary_top = get_attendance_summary(threshold=threshold, data_dir=data_dir)
    render_kpi_row(
        [
            {"label": "Total Records", "value": summary_top["total_records"]},
            {"label": "Present Entries", "value": summary_top["total_present"]},
            {"label": "Absent Entries", "value": summary_top["total_absent"]},
            {"label": "Avg. Attendance", "value": f"{summary_top['average_attendance_percentage']:.2f}%"},
            {"label": "Shortage Alerts", "value": summary_top["shortage_count"]},
        ]
    )

    if summary_top["shortage_count"] > 0:
        render_warning_alert(
            "Low-Attendance Warning",
            f"{summary_top['shortage_count']} student(s) currently fall below the {threshold:.1f}% threshold. "
            "Review the Shortages & Visualizations tab for detailed shortfalls.",
        )

    student_options = {format_student_option(s): s["student_id"] for s in students}
    subject_choices = get_subject_choices(include_general=True, include_custom=True)

    tab_record, tab_history, tab_summary = st.tabs(
        ["✍️ Record & Update", "📜 History & Daily Register", "📊 Shortages & Analytics"]
    )

    with tab_record:
        col_rec, col_upd = st.columns(2)

        with col_rec:
            with st.container(border=True):
                render_section_header(
                    "Record Attendance",
                    "One daily entry per student per date; subject context is tagged cleanly in remarks.",
                )
                rec_subject = st.selectbox("Subject / Session Context", subject_choices, key="att_rec_subject")
                with st.form("record_attendance_form"):
                    rec_label = st.selectbox("Student", list(student_options.keys()), key="att_rec_student")
                    rec_custom_subject = ""
                    if rec_subject == CUSTOM_SUBJECT_LABEL:
                        rec_custom_subject = st.text_input(
                            "Custom Subject Name",
                            placeholder="e.g., Discrete Mathematics",
                            key="att_rec_custom_subject",
                        )
                    rec_date = st.date_input("Attendance Date", value=date.today(), key="att_rec_date")
                    rec_status = st.radio(
                        "Status",
                        options=list(VALID_ATTENDANCE_STATUSES),
                        horizontal=True,
                        key="att_rec_status",
                    )
                    rec_remarks = st.text_input(
                        "Additional Remarks (optional)",
                        placeholder="e.g., Medical leave or Lab session",
                        key="att_rec_remarks",
                    )
                    if st.form_submit_button("Record Attendance", type="primary", width="stretch"):
                        sid = student_options[rec_label]
                        effective_subject = (
                            rec_custom_subject.strip()
                            if rec_subject == CUSTOM_SUBJECT_LABEL
                            else rec_subject
                        )
                        final_remarks = format_attendance_remarks(effective_subject, rec_remarks)
                        try:
                            saved = record_attendance(
                                sid,
                                rec_date,
                                rec_status,
                                remarks=final_remarks,
                                data_dir=data_dir,
                            )
                            _set_flash(
                                "success",
                                f"Recorded {saved['status']} for {saved['student_id']} on {saved['date']}.",
                            )
                            st.rerun()
                        except Exception as exc:
                            display_backend_error(exc)

        with col_upd:
            with st.container(border=True):
                render_section_header(
                    "Update Existing Attendance",
                    "Safely modify an existing (student, date) record without creating duplicates.",
                )
                with st.form("update_attendance_form"):
                    upd_label = st.selectbox("Student", list(student_options.keys()), key="att_upd_student")
                    upd_date = st.date_input("Recorded Date", value=date.today(), key="att_upd_date")
                    upd_status = st.radio(
                        "Updated Status",
                        options=list(VALID_ATTENDANCE_STATUSES),
                        horizontal=True,
                        key="att_upd_status",
                    )
                    upd_remarks = st.text_input(
                        "Updated Remarks (leave blank to keep existing)",
                        key="att_upd_remarks",
                    )
                    if st.form_submit_button("Update Attendance", width="stretch"):
                        sid = student_options[upd_label]
                        remarks_arg = upd_remarks if upd_remarks.strip() else None
                        try:
                            updated = update_attendance(
                                sid,
                                upd_date,
                                upd_status,
                                remarks=remarks_arg,
                                data_dir=data_dir,
                            )
                            _set_flash(
                                "success",
                                f"Updated {updated['student_id']} on {updated['date']} to {updated['status']}.",
                            )
                            st.rerun()
                        except Exception as exc:
                            display_backend_error(exc)

        with st.expander("📋 Bulk Daily Roll Call (All Registered Students)"):
            with st.form("bulk_attendance_form"):
                b_col1, b_col2 = st.columns(2)
                bulk_date = b_col1.date_input("Roll Call Date", value=date.today(), key="bulk_att_date")
                bulk_subject = b_col2.selectbox(
                    "Subject / Session Context",
                    get_subject_choices(include_general=True),
                    key="bulk_att_subject",
                )
                bulk_overwrite = st.checkbox(
                    "Overwrite existing attendance entries for this date",
                    value=False,
                    key="bulk_att_overwrite",
                )
                statuses: dict[str, str] = {}
                for s in students:
                    statuses[s["student_id"]] = st.radio(
                        f"{s['student_id']} — {s['full_name']}",
                        options=list(VALID_ATTENDANCE_STATUSES),
                        horizontal=True,
                        key=f"bulk_status_{s['student_id']}",
                    )
                if st.form_submit_button("Save Bulk Attendance", type="primary", width="stretch"):
                    batch_remarks = format_attendance_remarks(bulk_subject, "")
                    payload = [
                        {
                            "student_id": sid,
                            "date": bulk_date,
                            "status": status_val,
                            "remarks": batch_remarks,
                        }
                        for sid, status_val in statuses.items()
                    ]
                    try:
                        saved_batch = record_bulk_attendance(
                            payload,
                            overwrite=bulk_overwrite,
                            data_dir=data_dir,
                        )
                        _set_flash(
                            "success",
                            f"Saved {len(saved_batch)} attendance entries for {bulk_date.isoformat()}.",
                        )
                        st.rerun()
                    except Exception as exc:
                        display_backend_error(exc)

    with tab_history:
        with st.container(border=True):
            render_section_header("Student Attendance History")
            hist_label = st.selectbox("Select Student", list(student_options.keys()), key="att_hist_student")
            hist_sid = student_options[hist_label]

            use_date_range = st.checkbox("Filter by date range", value=False, key="att_use_date_range")
            start_d: date | None = None
            end_d: date | None = None
            if use_date_range:
                d1, d2 = st.columns(2)
                start_d = d1.date_input("Start Date", value=date(2026, 1, 1), key="att_start_date")
                end_d = d2.date_input("End Date", value=date.today(), key="att_end_date")

            try:
                pct = calculate_attendance_percentage(
                    hist_sid,
                    start_date=start_d,
                    end_date=end_d,
                    data_dir=data_dir,
                )
                single_summary = get_attendance_summary(
                    hist_sid,
                    threshold=threshold,
                    start_date=start_d,
                    end_date=end_d,
                    data_dir=data_dir,
                )
                history = get_student_attendance(
                    hist_sid,
                    start_date=start_d,
                    end_date=end_d,
                    data_dir=data_dir,
                )

                status_text = (
                    "No Records"
                    if single_summary["total_classes"] == 0
                    else ("Shortage" if single_summary["below_threshold"] else "Satisfactory")
                )
                status_tone = (
                    "neutral"
                    if single_summary["total_classes"] == 0
                    else ("danger" if single_summary["below_threshold"] else "success")
                )
                render_status_badges(
                    [
                        (f"Standing: {status_text}", status_tone),
                        (f"Present: {single_summary['present_classes']}", "success"),
                        (f"Absent: {single_summary['absent_classes']}", "danger"),
                        (f"Attendance: {pct:.2f}%", "info"),
                    ]
                )
                st.progress(min(max(pct / 100.0, 0.0), 1.0))

                render_data_table(
                    history,
                    {"date": "Date", "status": "Status", "remarks": "Remarks"},
                    empty_title="No attendance entries in range",
                    empty_message="No attendance records were found for this student and date range.",
                )
            except Exception as exc:
                display_backend_error(exc)

        with st.container(border=True):
            render_section_header("Daily Attendance Register (By Date)")
            reg_date = st.date_input("Inspect Date", value=date.today(), key="att_register_date")
            try:
                daily_rows = get_attendance_by_date(reg_date, include_student_details=True, data_dir=data_dir)
                render_data_table(
                    daily_rows,
                    {
                        "student_id": "Student ID",
                        "full_name": "Full Name",
                        "course": "Course",
                        "semester": "Semester",
                        "section": "Section",
                        "status": "Status",
                        "remarks": "Remarks",
                    },
                    empty_title=f"No records for {reg_date.isoformat()}",
                    empty_message="Select another date or record attendance in the Record & Update tab.",
                )
            except Exception as exc:
                display_backend_error(exc)

    with tab_summary:
        include_zero = st.checkbox(
            "Include students with 0 recorded classes in shortage alerts",
            value=False,
            key="att_include_zero",
        )
        try:
            shortages = get_attendance_shortage_students(
                threshold=threshold,
                include_zero_classes=include_zero,
                data_dir=data_dir,
            )
            all_att = collect_all_attendance_records(students, data_dir=data_dir)
            trend_rows = build_attendance_trend(all_att)

            c_left, c_right = st.columns([3, 2])
            with c_left:
                recorded = [s for s in summary_top["students"] if s["total_classes"] > 0]
                if recorded:
                    render_chart_card(
                        "Student Attendance Overview",
                        plot_attendance_overview(recorded, threshold=threshold),
                        subtitle=f"Students below {threshold:.0f}% are highlighted in red.",
                    )
                else:
                    render_empty_state("No attendance records", "Log attendance to visualize per-student bars.")
            with c_right:
                if summary_top["total_records"] > 0:
                    render_chart_card(
                        "Present vs. Absent Split",
                        plot_attendance_split(summary_top["total_present"], summary_top["total_absent"]),
                        subtitle="Aggregate record distribution.",
                    )
                else:
                    render_empty_state("No split data", "Record attendance entries first.")

            if trend_rows:
                render_chart_card(
                    "Daily Attendance Trend",
                    plot_attendance_trend(trend_rows, threshold=threshold),
                    subtitle="Cohort present percentage by recorded date.",
                )

            with st.container(border=True):
                render_section_header(
                    f"Students Below {threshold:.1f}% Attendance",
                    badge=(f"{len(shortages)} flagged", "danger" if shortages else "success"),
                )
                if shortages:
                    render_data_table(
                        shortages,
                        {
                            "student_id": "Student ID",
                            "full_name": "Full Name",
                            "course": "Course",
                            "semester": "Semester",
                            "present_classes": "Present",
                            "total_classes": "Total",
                            "attendance_percentage": "Attendance (%)",
                            "shortfall": "Shortfall (%)",
                        },
                    )
                else:
                    st.success(f"All eligible students meet the {threshold:.1f}% attendance threshold.")

            with st.container(border=True):
                render_section_header(
                    "Subject / Session-wise Attendance Summary",
                    "Aggregated from subject tags stored inside attendance remarks.",
                )
                subj_att = get_subject_attendance_summary(data_dir=data_dir)
                render_data_table(
                    subj_att,
                    {
                        "subject": "Subject / Session",
                        "students_covered": "Students",
                        "total_records": "Total Records",
                        "present_records": "Present",
                        "absent_records": "Absent",
                        "attendance_percentage": "Attendance (%)",
                    },
                    empty_title="No subject/session records",
                    empty_message="Record attendance entries to populate subject/session breakdown.",
                )
        except Exception as exc:
            display_backend_error(exc)


# ---------------------------------------------------------------------------
# D. Marks Management
# ---------------------------------------------------------------------------
def render_marks_management(*, data_dir: str | Path | None = None) -> None:
    """Render Subject Marks Entry, Updates, Grade Badges, Semester Result Cards, and Charts."""
    render_page_header(
        "Marks Management",
        "Record examination scores with configured maximum caps, inspect letter grades and semester results, and review subject charts.",
        eyebrow="EXAMINATIONS & GRADING",
        badge_text=f"Pass Mark: {PASS_PERCENTAGE:.0f}%",
    )

    students = get_all_students(data_dir=data_dir)
    if not students:
        render_empty_state(
            "No registered students yet",
            "Register students in Student Management or load sample data before entering examination marks.",
        )
        return

    student_options = {format_student_option(s): s for s in students}
    subject_choices = get_subject_choices(include_custom=True)

    tab_entry, tab_student, tab_all = st.tabs(
        ["✍️ Enter / Update Marks", "🎓 Semester Result Card", "📊 All Results & Charts"]
    )

    with tab_entry:
        with st.container(border=True):
            render_section_header(
                "Examination Marks Entry",
                "Select a student and subject; backend rules enforce configured theory (100) and lab (50) maximum marks.",
            )
            sel_col1, sel_col2 = st.columns(2)
            sel_label = sel_col1.selectbox("Select Student", list(student_options.keys()), key="marks_entry_student")
            sel_student = student_options[sel_label]
            sel_sid = sel_student["student_id"]

            sel_subject = sel_col2.selectbox("Select Subject", subject_choices, key="marks_entry_subject")
            is_custom = sel_subject == CUSTOM_SUBJECT_LABEL
            configured_max = DEFAULT_MAX_MARKS if is_custom else get_subject_max_marks(sel_subject)

            render_status_badges(
                [
                    (f"Student: {sel_sid}", "info"),
                    (f"Current Semester: {sel_student['semester']}", "violet"),
                    (
                        "Custom Max Marks Enabled"
                        if is_custom
                        else f"Configured Max Marks: {configured_max:.1f}",
                        "neutral",
                    ),
                ]
            )

            with st.form("marks_entry_form"):
                c1, c2 = st.columns(2)
                custom_subject = ""
                if is_custom:
                    custom_subject = c1.text_input(
                        "Custom Subject Name *",
                        placeholder="e.g., Cloud Computing",
                        key="marks_custom_subject",
                    )
                    custom_max = c2.number_input(
                        "Maximum Marks *",
                        value=float(DEFAULT_MAX_MARKS),
                        step=5.0,
                        key="marks_custom_max",
                    )
                else:
                    custom_max = configured_max

                sem_val = c1.number_input(
                    "Semester",
                    min_value=MIN_SEMESTER,
                    max_value=MAX_SEMESTER,
                    value=int(sel_student["semester"]),
                    step=1,
                    key="marks_semester",
                )
                marks_val = c2.number_input(
                    "Marks Obtained",
                    value=0.0,
                    step=0.5,
                    help=f"Must be between 0 and {custom_max:.1f}.",
                    key="marks_obtained",
                )
                action = st.radio(
                    "Action",
                    options=["Add New Marks Record", "Update Existing Marks Record"],
                    horizontal=True,
                    key="marks_action",
                )
                if st.form_submit_button("Save Marks", type="primary", width="stretch"):
                    target_subject = custom_subject if is_custom else sel_subject
                    max_arg = float(custom_max) if is_custom else None
                    try:
                        if action == "Add New Marks Record":
                            saved = add_marks(
                                sel_sid,
                                target_subject,
                                float(marks_val),
                                semester=int(sem_val),
                                max_marks=max_arg,
                                data_dir=data_dir,
                            )
                            verb = "Added"
                        else:
                            saved = update_marks(
                                sel_sid,
                                target_subject,
                                float(marks_val),
                                semester=int(sem_val),
                                max_marks=max_arg,
                                data_dir=data_dir,
                            )
                            verb = "Updated"
                        _set_flash(
                            "success",
                            f"{verb} marks for {saved['student_id']} — {saved['subject']} (Sem {saved['semester']}): "
                            f"{saved['marks_obtained']:.1f}/{saved['max_marks']:.1f} ({saved['percentage']:.2f}%, Grade {saved['grade']}).",
                        )
                        st.rerun()
                    except Exception as exc:
                        display_backend_error(exc)

    with tab_student:
        with st.container(border=True):
            render_section_header("Student Academic Performance & Semester Result")
            v1, v2 = st.columns([3, 1])
            view_label = v1.selectbox("Select Student", list(student_options.keys()), key="marks_view_student")
            view_student = student_options[view_label]
            view_sid = view_student["student_id"]

            sem_choice = v2.selectbox(
                "Semester",
                options=["Current Semester"] + [f"Semester {i}" for i in range(MIN_SEMESTER, MAX_SEMESTER + 1)],
                key="marks_view_semester",
            )
            target_sem = None if sem_choice == "Current Semester" else int(sem_choice.split()[-1])

            try:
                summary = get_semester_result_summary(view_sid, semester=target_sem, data_dir=data_dir)
                totals = calculate_total_marks(view_sid, semester=summary["semester"], data_dir=data_dir)
                overall_pct = calculate_student_percentage(view_sid, semester=summary["semester"], data_dir=data_dir)
                overall_grade = calculate_grade(overall_pct) if totals["subject_count"] > 0 else "N/A"
                records = get_student_marks(view_sid, semester=summary["semester"], data_dir=data_dir)

                status_tone = (
                    "success"
                    if summary["result_status"] == "Pass"
                    else ("danger" if summary["result_status"] == "Fail" else "neutral")
                )
                render_status_badges(
                    [
                        (f"Semester {summary['semester']}", "violet"),
                        (f"Grade: {overall_grade}", grade_tone(overall_grade)),
                        (f"Result: {summary['result_status']}", status_tone),
                        (f"Subjects: {totals['subject_count']}", "info"),
                    ]
                )

                render_kpi_row(
                    [
                        {
                            "label": "Total Marks",
                            "value": f"{totals['total_marks_obtained']:.1f} / {totals['total_max_marks']:.1f}",
                        },
                        {"label": "Overall Percentage", "value": f"{overall_pct:.2f}%"},
                        {"label": "Grade", "value": overall_grade},
                        {"label": "Result Status", "value": summary["result_status"]},
                    ]
                )

                if records:
                    st.progress(min(max(overall_pct / 100.0, 0.0), 1.0))
                    render_data_table(
                        records,
                        {
                            "semester": "Semester",
                            "subject": "Subject",
                            "marks_obtained": "Marks Obtained",
                            "max_marks": "Max Marks",
                            "percentage": "Percentage (%)",
                            "grade": "Grade",
                            "passed": "Passed",
                        },
                    )

                    if summary["highest_subject"] and summary["lowest_subject"]:
                        b1, b2 = st.columns(2)
                        b1.success(
                            f"**Highest Subject:** {summary['highest_subject']['subject']} — "
                            f"{summary['highest_subject']['percentage']:.2f}%"
                        )
                        b2.info(
                            f"**Lowest Subject:** {summary['lowest_subject']['subject']} — "
                            f"{summary['lowest_subject']['percentage']:.2f}%"
                        )

                    render_chart_card(
                        "Subject-wise Score Breakdown",
                        plot_student_subject_marks(records, pass_percentage=PASS_PERCENTAGE),
                        subtitle=f"Individual subject percentages for {view_student['full_name']}.",
                    )
                else:
                    render_empty_state(
                        f"No marks recorded for Semester {summary['semester']}",
                        f"Enter examination scores for {view_student['full_name']} in the Enter / Update Marks tab.",
                    )
            except Exception as exc:
                display_backend_error(exc)

    with tab_all:
        try:
            all_results = get_all_semester_results(data_dir=data_dir)
            subject_stats = get_subject_statistics(data_dir=data_dir)

            with st.container(border=True):
                render_section_header(
                    "All Student Semester Results",
                    badge=(f"{len(all_results)} student(s)", "info"),
                )
                render_data_table(
                    all_results,
                    {
                        "student_id": "Student ID",
                        "full_name": "Full Name",
                        "course": "Course",
                        "semester": "Semester",
                        "subject_count": "Subjects",
                        "total_marks_obtained": "Obtained",
                        "total_max_marks": "Max Marks",
                        "percentage": "Percentage (%)",
                        "grade": "Grade",
                        "result_status": "Status",
                    },
                    empty_title="No semester results yet",
                    empty_message="Add student marks to view consolidated semester results.",
                )

            if subject_stats:
                render_chart_card(
                    "Subject-wise Performance Comparison",
                    plot_subject_performance(subject_stats, pass_percentage=PASS_PERCENTAGE),
                    subtitle="Average percentage per subject across all recorded examinations.",
                )
            else:
                render_empty_state("No subject marks available", "Enter marks to visualize subject averages.")
        except Exception as exc:
            display_backend_error(exc)


# ---------------------------------------------------------------------------
# E. Academic Analytics
# ---------------------------------------------------------------------------
def render_academic_analytics(threshold: float, *, data_dir: str | Path | None = None) -> None:
    """Render Cohort Filters, Descriptive KPIs, Grade/Course/Subject Charts, and Comparison Workspace."""
    render_page_header(
        "Academic Analytics",
        "Analyze class performance, grade distributions, subject benchmarks, at-risk factors, and attendance-vs-score relationships.",
        eyebrow="DESCRIPTIVE ANALYTICS WORKSPACE",
        badge_text="Pandas • NumPy • Matplotlib",
    )

    all_students = get_all_students(data_dir=data_dir)
    if not all_students:
        render_empty_state(
            "No student records available for analytics",
            "Add students or click Load Sample Data in the sidebar to unlock cohort analytics.",
        )
        return

    courses = sorted({s["course"] for s in all_students})
    semesters = sorted({s["semester"] for s in all_students})
    sections = sorted({s["section"] for s in all_students})

    with st.container(border=True):
        render_section_header("Cohort Filters")
        f1, f2, f3, f4 = st.columns(4)
        c_filter = f1.selectbox("Course", ["All"] + courses, key="analytics_course")
        s_filter = f2.selectbox("Semester", ["All"] + [str(s) for s in semesters], key="analytics_semester")
        sec_filter = f3.selectbox("Section", ["All"] + sections, key="analytics_section")
        marks_risk_limit = f4.number_input(
            "Marks Risk Threshold (%)",
            min_value=0.0,
            max_value=100.0,
            value=float(PASS_PERCENTAGE),
            step=5.0,
            key="analytics_marks_threshold",
        )

    course_arg = None if c_filter == "All" else c_filter
    sem_arg = None if s_filter == "All" else int(s_filter)
    sec_arg = None if sec_filter == "All" else sec_filter

    overview = get_class_overview(
        course=course_arg,
        semester=sem_arg,
        section=sec_arg,
        attendance_threshold=threshold,
        data_dir=data_dir,
    )
    subject_summary = get_subject_performance_summary(
        course=course_arg,
        semester=sem_arg,
        section=sec_arg,
        pass_percentage=marks_risk_limit,
        data_dir=data_dir,
    )
    top_performers = get_top_performers(
        limit=10,
        course=course_arg,
        semester=sem_arg,
        section=sec_arg,
        data_dir=data_dir,
    )
    at_risk = get_at_risk_students(
        attendance_threshold=threshold,
        marks_threshold=marks_risk_limit,
        course=course_arg,
        semester=sem_arg,
        section=sec_arg,
        data_dir=data_dir,
    )
    course_dist = get_course_distribution(data_dir=data_dir)

    render_section_header("Class Performance Overview")
    render_kpi_row(
        [
            {"label": "Students in Cohort", "value": overview["total_students"]},
            {"label": "Mean Marks %", "value": f"{overview['average_marks_percentage']:.2f}%"},
            {"label": "Median Marks %", "value": f"{overview['median_marks_percentage']:.2f}%"},
            {"label": "Pass Rate", "value": f"{overview['pass_rate']:.2f}%"},
        ]
    )
    render_kpi_row(
        [
            {"label": "Highest Marks %", "value": f"{overview['highest_marks_percentage']:.2f}%"},
            {"label": "Lowest Marks %", "value": f"{overview['lowest_marks_percentage']:.2f}%"},
            {"label": "Std. Deviation", "value": f"{overview['std_marks_percentage']:.2f}%"},
            {"label": "Avg. Attendance %", "value": f"{overview['average_attendance_percentage']:.2f}%"},
        ]
    )

    c_left, c_right = st.columns(2)
    with c_left:
        if overview["grade_distribution"]:
            render_chart_card(
                "Grade Distribution",
                plot_grade_distribution(overview["grade_distribution"]),
                subtitle="Student counts across letter grades in the selected cohort.",
            )
        else:
            with st.container(border=True):
                render_section_header("Grade Distribution")
                render_empty_state("No grades recorded", "Enter marks for this cohort to see grade counts.")

    with c_right:
        if course_dist:
            render_chart_card(
                "Course & Semester Distribution",
                plot_course_distribution(course_dist),
                subtitle="Institution-wide student enrollment by program.",
            )
        else:
            with st.container(border=True):
                render_section_header("Course & Semester Distribution")
                render_empty_state("No enrollment data", "Register students to populate program counts.")

    if subject_summary:
        render_chart_card(
            "Subject-wise Comparison",
            plot_subject_performance(subject_summary, pass_percentage=marks_risk_limit),
            subtitle="Average percentage by subject against the active marks threshold.",
            badge=(f"{len(subject_summary)} subject(s)", "violet"),
        )
        with st.container(border=True):
            render_section_header("Subject-wise Statistical Summary")
            render_data_table(
                subject_summary,
                {
                    "subject": "Subject",
                    "student_count": "Students",
                    "average_marks": "Avg Marks",
                    "max_marks": "Max Marks",
                    "average_percentage": "Avg %",
                    "median_percentage": "Median %",
                    "highest_percentage": "Highest %",
                    "lowest_percentage": "Lowest %",
                    "std_percentage": "Std Dev %",
                    "pass_rate": "Pass Rate %",
                },
            )
    else:
        render_empty_state(
            "No subject-wise marks for selected filters",
            "Broaden your cohort filters or add examination marks to view subject statistics.",
        )

    att_summary = get_attendance_summary(threshold=threshold, data_dir=data_dir)
    sem_results = get_all_semester_results(
        course=course_arg,
        semester=sem_arg,
        section=sec_arg,
        data_dir=data_dir,
    )
    comparison = build_attendance_marks_comparison(att_summary, sem_results)
    if comparison:
        corr = compute_descriptive_correlation(comparison)
        badge = (f"Pearson r = {corr:+.3f}", "violet") if corr is not None else (f"{len(comparison)} paired", "info")
        render_chart_card(
            "Attendance vs. Academic Performance",
            plot_attendance_vs_marks(
                comparison,
                attendance_threshold=threshold,
                marks_threshold=marks_risk_limit,
            ),
            subtitle="Students below either threshold are highlighted in red.",
            badge=badge,
        )
    else:
        with st.container(border=True):
            render_section_header("Attendance vs. Academic Performance")
            render_empty_state(
                "Insufficient paired data",
                "At least one student with both attendance and marks records is needed for comparison.",
            )

    col_top, col_risk = st.columns(2)
    with col_top:
        with st.container(border=True):
            render_section_header(
                "Top Performers",
                badge=(f"Top {len(top_performers)}", "success"),
            )
            render_data_table(
                top_performers,
                {
                    "rank": "Rank",
                    "student_id": "Student ID",
                    "full_name": "Full Name",
                    "percentage": "Percentage (%)",
                    "grade": "Grade",
                },
                empty_title="No graded students",
                empty_message="No marks exist for this cohort yet.",
            )

    with col_risk:
        with st.container(border=True):
            render_section_header(
                "At-Risk Students",
                badge=(f"{len(at_risk)} flagged", "danger" if at_risk else "success"),
            )
            if at_risk:
                risk_rows = [{**item, "reasons": "; ".join(item["risk_reasons"])} for item in at_risk]
                render_data_table(
                    risk_rows,
                    {
                        "student_id": "Student ID",
                        "full_name": "Full Name",
                        "attendance_percentage": "Attendance (%)",
                        "marks_percentage": "Marks (%)",
                        "reasons": "Risk Factors",
                    },
                )
            else:
                st.success("No at-risk students identified for the selected filters.")


# ---------------------------------------------------------------------------
# F. Reports and Exports
# ---------------------------------------------------------------------------
def render_reports_and_exports(threshold: float, *, data_dir: str | Path | None = None) -> None:
    """Render Individual Academic Report Cards and Formula-Safe Bulk CSV Export Catalog."""
    render_page_header(
        "Reports & Exports",
        "Preview individual academic report cards and download formula-safe CSV exports powered by utils/reports.py.",
        eyebrow="REPORTING CENTER",
        badge_text="Formula-Safe CSV",
    )

    students = get_all_students(data_dir=data_dir)
    if not students:
        render_empty_state(
            "No records available to export",
            "Register students or click Load Sample Data in the sidebar to generate reports and CSV exports.",
        )
        return

    with st.container(border=True):
        render_section_header(
            "1. Individual Student Academic Report Card",
            "Combines profile, attendance standing, subject marks, and overall remarks.",
        )
        student_options = {format_student_option(s): s for s in students}
        r1, r2 = st.columns([3, 1])
        rep_label = r1.selectbox("Select Student", list(student_options.keys()), key="report_student_select")
        rep_student = student_options[rep_label]
        rep_sid = rep_student["student_id"]

        rep_sem_choice = r2.selectbox(
            "Semester",
            options=["Current Semester"] + [f"Semester {i}" for i in range(MIN_SEMESTER, MAX_SEMESTER + 1)],
            key="report_semester_select",
        )
        rep_sem = None if rep_sem_choice == "Current Semester" else int(rep_sem_choice.split()[-1])

        try:
            report = generate_student_academic_report(
                rep_sid,
                semester=rep_sem,
                attendance_threshold=threshold,
                data_dir=data_dir,
            )
            att_st = report["standing"]["attendance_status"]
            acad_st = report["standing"]["academic_status"]
            render_status_badges(
                [
                    (f"Attendance: {att_st}", "success" if att_st == "Satisfactory" else ("danger" if att_st == "Shortage" else "neutral")),
                    (f"Academic: {acad_st}", "success" if acad_st == "Pass" else ("danger" if acad_st == "Fail" else "neutral")),
                    (f"Grade: {report['academics']['grade']}", grade_tone(report["academics"]["grade"])),
                ]
            )

            report_text = format_student_report_text(report)
            st.code(report_text, language="text")

            dl1, dl2 = st.columns(2)
            dl1.download_button(
                label="⬇️ Download Report Card (.txt)",
                data=report_text,
                file_name=f"{rep_sid}_sem{report['academics']['semester']}_report.txt",
                mime="text/plain",
                width="stretch",
                key="dl_student_report_txt",
            )
            subject_rows = report["academics"]["subjects"]
            if subject_rows:
                dl2.download_button(
                    label="⬇️ Download Student Marks (.csv)",
                    data=report_rows_to_csv_string(subject_rows),
                    file_name=f"{rep_sid}_sem{report['academics']['semester']}_marks.csv",
                    mime="text/csv",
                    width="stretch",
                    key="dl_student_marks_csv",
                )
            else:
                dl2.info("No marks recorded for this student/semester to export as CSV.")
        except Exception as exc:
            display_backend_error(exc)

    render_section_header(
        "2. Bulk CSV Export Catalog",
        "All CSV files sanitize spreadsheet formula prefixes (=, +, -, @) automatically.",
    )

    attendance_records = collect_all_attendance_records(students, data_dir=data_dir)
    attendance_summary = get_attendance_summary(threshold=threshold, data_dir=data_dir)["students"]
    attendance_shortages = get_attendance_shortage_students(threshold=threshold, data_dir=data_dir)
    marks_records = collect_all_marks_records(students, data_dir=data_dir)
    semester_results = [
        {
            "student_id": r["student_id"],
            "full_name": r["full_name"],
            "course": r["course"],
            "semester": r["semester"],
            "section": r["section"],
            "subject_count": r["subject_count"],
            "total_marks_obtained": r["total_marks_obtained"],
            "total_max_marks": r["total_max_marks"],
            "percentage": r["percentage"],
            "grade": r["grade"],
            "result_status": r["result_status"],
            "failed_subjects": ", ".join(r["failed_subjects"]),
        }
        for r in get_all_semester_results(data_dir=data_dir)
    ]
    subject_stats = get_subject_statistics(data_dir=data_dir)
    at_risk_rows = [
        {
            "student_id": item["student_id"],
            "full_name": item["full_name"],
            "course": item["course"],
            "semester": item["semester"],
            "section": item["section"],
            "attendance_percentage": item["attendance_percentage"],
            "marks_percentage": item["marks_percentage"],
            "grade": item["grade"],
            "risk_reasons": "; ".join(item["risk_reasons"]),
        }
        for item in get_at_risk_students(attendance_threshold=threshold, data_dir=data_dir)
    ]

    export_specs: list[tuple[str, str, list[dict[str, Any]], str, str, str]] = [
        ("Student Directory", f"{len(students)} student(s)", students, "edutrack_students.csv", "dl_all_students", "info"),
        (
            "Attendance Records",
            f"{len(attendance_records)} record(s)",
            attendance_records,
            "edutrack_attendance_records.csv",
            "dl_all_attendance",
            "info",
        ),
        (
            "Attendance Summary",
            f"{len(attendance_summary)} student(s)",
            attendance_summary,
            "edutrack_attendance_summary.csv",
            "dl_att_summary",
            "violet",
        ),
        (
            "Attendance Shortages",
            f"{len(attendance_shortages)} below {threshold:.0f}%",
            attendance_shortages,
            "edutrack_attendance_shortages.csv",
            "dl_att_shortages",
            "danger" if attendance_shortages else "success",
        ),
        (
            "Subject Marks Records",
            f"{len(marks_records)} entry/entries",
            marks_records,
            "edutrack_marks_records.csv",
            "dl_all_marks",
            "info",
        ),
        (
            "Semester Results Summary",
            f"{len(semester_results)} student(s)",
            semester_results,
            "edutrack_semester_results.csv",
            "dl_sem_results",
            "violet",
        ),
        (
            "Subject Analytics",
            f"{len(subject_stats)} subject(s)",
            subject_stats,
            "edutrack_subject_analytics.csv",
            "dl_subj_analytics",
            "violet",
        ),
        (
            "At-Risk Students",
            f"{len(at_risk_rows)} flagged",
            at_risk_rows,
            "edutrack_at_risk_students.csv",
            "dl_at_risk",
            "danger" if at_risk_rows else "success",
        ),
    ]

    for idx in range(0, len(export_specs), 2):
        cols = st.columns(2)
        for col, (title, subtitle, rows, filename, key, tone) in zip(cols, export_specs[idx : idx + 2]):
            with col:
                with st.container(border=True):
                    render_section_header(title, badge=(subtitle, tone))
                    if rows:
                        with st.expander(f"Preview {title}", expanded=False):
                            st.dataframe(build_dataframe(rows), width="stretch", hide_index=True)
                        st.download_button(
                            label=f"⬇️ Download {filename}",
                            data=report_rows_to_csv_string(rows),
                            file_name=filename,
                            mime="text/csv",
                            width="stretch",
                            key=key,
                        )
                    else:
                        st.caption("No records available for this export.")
