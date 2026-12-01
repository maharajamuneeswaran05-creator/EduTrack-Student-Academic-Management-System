"""Modular page renderers for the EduTrack Streamlit frontend.

Every calculation, validation, persistence action, analytics query, and report
export delegates directly to Member 1's backend modules.
"""

from __future__ import annotations

from datetime import date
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
    plot_attendance_vs_marks,
    plot_course_distribution,
    plot_grade_distribution,
    plot_student_subject_marks,
    plot_subject_performance,
    render_chart,
)
from frontend.helpers import (
    CUSTOM_SUBJECT_LABEL,
    build_attendance_marks_comparison,
    build_dataframe,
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
    """Render the executive Dashboard with KPI metrics, charts, and alert tables."""
    st.title("Academic Dashboard")
    st.caption(
        "Real-time overview of registered students, daily attendance, examination "
        "performance, and academic intervention priorities."
    )

    stats = get_dashboard_statistics(attendance_threshold=threshold, data_dir=data_dir)
    att_summary = get_attendance_summary(threshold=threshold, data_dir=data_dir)
    top_performers = get_top_performers(limit=5, data_dir=data_dir)
    shortages = get_attendance_shortage_students(threshold=threshold, data_dir=data_dir)
    at_risk = get_at_risk_students(attendance_threshold=threshold, data_dir=data_dir)
    subject_stats = get_subject_statistics(data_dir=data_dir)

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Registered Students", stats["total_students"], border=True)
    col2.metric("Attendance Records", att_summary["total_records"], border=True)
    col3.metric(
        "Avg. Attendance",
        f"{stats['average_attendance_percentage']:.2f}%",
        border=True,
    )
    col4.metric(
        "Avg. Academic Score",
        f"{stats['average_marks_percentage']:.2f}%",
        border=True,
    )
    col5.metric("Pass Rate", f"{stats['pass_rate']:.2f}%", border=True)

    if stats["total_students"] == 0:
        st.info(
            "No student records found yet. Register your first student in **Student Management** "
            "or click **Load Sample Data** in the sidebar to explore EduTrack with demonstration records."
        )
        return

    st.divider()
    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.subheader("Subject-wise Performance")
        if subject_stats:
            render_chart(plot_subject_performance(subject_stats, pass_percentage=PASS_PERCENTAGE))
        else:
            st.info("No subject marks recorded yet.")

    with chart_right:
        st.subheader("Attendance Overview")
        recorded_students = [s for s in att_summary["students"] if s["total_classes"] > 0]
        if recorded_students:
            render_chart(plot_attendance_overview(recorded_students, threshold=threshold))
        else:
            st.info("No attendance records logged yet.")

    st.divider()
    tab_top, tab_shortage, tab_risk = st.tabs(
        [
            f"Top Performers ({len(top_performers)})",
            f"Low Attendance ({len(shortages)})",
            f"Needs Academic Attention ({len(at_risk)})",
        ]
    )

    with tab_top:
        if top_performers:
            df_top = build_dataframe(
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
            )
            st.dataframe(df_top, width="stretch", hide_index=True)
        else:
            st.info("No graded students available to rank yet.")

    with tab_shortage:
        if shortages:
            df_short = build_dataframe(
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
            st.dataframe(df_short, width="stretch", hide_index=True)
        else:
            st.success(f"No students are currently below the {threshold:.1f}% attendance threshold.")

    with tab_risk:
        if at_risk:
            risk_rows = [
                {
                    **item,
                    "reasons_text": "; ".join(item["risk_reasons"]),
                }
                for item in at_risk
            ]
            df_risk = build_dataframe(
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
            st.dataframe(df_risk, width="stretch", hide_index=True)
        else:
            st.success("No students are currently flagged for academic or attendance intervention.")


# ---------------------------------------------------------------------------
# B. Student Management
# ---------------------------------------------------------------------------
def render_student_management(*, data_dir: str | Path | None = None) -> None:
    """Render Student Directory, Search, Registration, Update, and Confirmed Delete."""
    st.title("Student Management")
    st.caption("Register new students, search the directory, update profiles, and manage records.")

    all_students = get_all_students(data_dir=data_dir)
    tab_dir, tab_add, tab_update, tab_delete = st.tabs(
        ["Directory & Search", "Add Student", "Update Student", "Delete Student"]
    )

    with tab_dir:
        st.subheader("Student Directory")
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

        courses = sorted({s["course"] for s in all_students})
        semesters = sorted({s["semester"] for s in all_students})
        sections = sorted({s["section"] for s in all_students})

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

            st.caption(f"Showing {len(records)} of {len(all_students)} registered student(s).")
            if records:
                st.dataframe(build_dataframe(records, _STUDENT_LABELS), width="stretch", hide_index=True)

                st.divider()
                st.subheader("Student Profile Inspector")
                profile_options = {format_student_option(r): r["student_id"] for r in records}
                prof_label = st.selectbox(
                    "Inspect Student Profile",
                    list(profile_options.keys()),
                    key="student_profile_select",
                )
                prof_id = profile_options[prof_label]
                profile = get_student_by_id(prof_id, data_dir=data_dir)
                prof_att = get_attendance_summary(prof_id, data_dir=data_dir)
                prof_acad = get_semester_result_summary(prof_id, data_dir=data_dir)

                with st.container(border=True):
                    p1, p2, p3 = st.columns(3)
                    p1.markdown(f"**{profile['full_name']}** (`{profile['student_id']}`)")
                    p1.caption(f"Course: {profile['course']} | Sem {profile['semester']}-{profile['section']}")
                    p2.markdown(f"**Email:** {profile['email']}")
                    p2.markdown(f"**Phone:** {profile['phone_number']} | **Admitted:** {profile['admission_date']}")
                    p3.markdown(
                        f"**Attendance:** {prof_att['attendance_percentage']:.2f}% "
                        f"({prof_att['present_classes']}/{prof_att['total_classes']})"
                    )
                    p3.markdown(
                        f"**Academic Standing:** {prof_acad['result_status']} "
                        f"({prof_acad['percentage']:.2f}%, Grade {prof_acad['grade']})"
                    )
            else:
                st.info("No student records match the current search or filter criteria.")
        except Exception as exc:
            display_backend_error(exc)

    with tab_add:
        st.subheader("Register New Student")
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
        st.subheader("Update Student Information")
        if not all_students:
            st.info("No students registered yet. Add a student first to enable profile updates.")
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
                st.caption(f"Editing immutable Student ID: `{current['student_id']}`")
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
        st.subheader("Delete Student Record")
        if not all_students:
            st.info("No students registered to delete.")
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
                st.warning(
                    f"You are about to permanently remove **{target['full_name']}** "
                    f"(`{target['student_id']}` — {target['course']}, Sem {target['semester']}-{target['section']})."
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
    """Render Daily/Bulk Attendance Recording, History, Percentage, Shortages, and Charts."""
    st.title("Attendance Management")
    st.caption(
        "Record daily attendance, inspect student histories, track attendance percentages, "
        "and detect shortage alerts."
    )

    students = get_all_students(data_dir=data_dir)
    if not students:
        st.info("Register students in **Student Management** (or load sample data) before recording attendance.")
        return

    student_options = {format_student_option(s): s["student_id"] for s in students}
    subject_choices = get_subject_choices(include_general=True, include_custom=True)

    tab_record, tab_history, tab_summary = st.tabs(
        ["Record & Update Attendance", "History & Daily Register", "Shortages & Visualizations"]
    )

    with tab_record:
        col_rec, col_upd = st.columns(2)

        with col_rec:
            st.subheader("Record Attendance")
            st.caption(
                "Backend storage enforces one daily record per student per date. "
                "Selecting a subject tags the session context inside `remarks`."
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
                    placeholder="e.g., Medical leave or On duty",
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
            st.subheader("Update Existing Attendance")
            st.caption("Modify an already recorded `(student, date)` entry.")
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

        with st.expander("Bulk Daily Roll Call (All Registered Students)"):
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
        st.subheader("Student Attendance History")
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

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Attendance %", f"{pct:.2f}%", border=True)
            m2.metric("Present Classes", single_summary["present_classes"], border=True)
            m3.metric("Absent Classes", single_summary["absent_classes"], border=True)
            status_text = (
                "No Records"
                if single_summary["total_classes"] == 0
                else ("Shortage" if single_summary["below_threshold"] else "Satisfactory")
            )
            m4.metric("Standing", status_text, border=True)

            if history:
                df_hist = build_dataframe(
                    history,
                    {
                        "date": "Date",
                        "status": "Status",
                        "remarks": "Remarks",
                    },
                )
                st.dataframe(df_hist, width="stretch", hide_index=True)
            else:
                st.info("No attendance entries found for this student in the selected range.")
        except Exception as exc:
            display_backend_error(exc)

        st.divider()
        st.subheader("Daily Attendance Register (By Date)")
        reg_date = st.date_input("Inspect Date", value=date.today(), key="att_register_date")
        try:
            daily_rows = get_attendance_by_date(reg_date, include_student_details=True, data_dir=data_dir)
            if daily_rows:
                df_daily = build_dataframe(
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
                )
                st.dataframe(df_daily, width="stretch", hide_index=True)
            else:
                st.info(f"No attendance records recorded on {reg_date.isoformat()}.")
        except Exception as exc:
            display_backend_error(exc)

    with tab_summary:
        st.subheader("Attendance Summary & Shortage Detection")
        include_zero = st.checkbox(
            "Include students with 0 recorded classes in shortage alerts",
            value=False,
            key="att_include_zero",
        )
        try:
            summary = get_attendance_summary(threshold=threshold, data_dir=data_dir)
            shortages = get_attendance_shortage_students(
                threshold=threshold,
                include_zero_classes=include_zero,
                data_dir=data_dir,
            )

            s1, s2, s3, s4 = st.columns(4)
            s1.metric("Total Records", summary["total_records"], border=True)
            s2.metric("Total Present", summary["total_present"], border=True)
            s3.metric("Total Absent", summary["total_absent"], border=True)
            s4.metric("Shortage Count", len(shortages), border=True)

            c_left, c_right = st.columns([3, 2])
            with c_left:
                recorded = [s for s in summary["students"] if s["total_classes"] > 0]
                if recorded:
                    render_chart(plot_attendance_overview(recorded, threshold=threshold))
                else:
                    st.info("No attendance records to visualize yet.")
            with c_right:
                if summary["total_records"] > 0:
                    render_chart(plot_attendance_split(summary["total_present"], summary["total_absent"]))
                else:
                    st.info("No Present/Absent split available yet.")

            st.subheader(f"Students Below {threshold:.1f}% Attendance")
            if shortages:
                st.dataframe(
                    build_dataframe(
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
                    ),
                    width="stretch",
                    hide_index=True,
                )
            else:
                st.success(f"All eligible students meet the {threshold:.1f}% attendance threshold.")

            st.divider()
            st.subheader("Subject / Session-wise Attendance Summary")
            subj_att = get_subject_attendance_summary(data_dir=data_dir)
            if subj_att:
                st.dataframe(
                    build_dataframe(
                        subj_att,
                        {
                            "subject": "Subject / Session",
                            "students_covered": "Students",
                            "total_records": "Total Records",
                            "present_records": "Present",
                            "absent_records": "Absent",
                            "attendance_percentage": "Attendance (%)",
                        },
                    ),
                    width="stretch",
                    hide_index=True,
                )
            else:
                st.info("No attendance records available for subject/session analysis yet.")
        except Exception as exc:
            display_backend_error(exc)


# ---------------------------------------------------------------------------
# D. Marks Management
# ---------------------------------------------------------------------------
def render_marks_management(*, data_dir: str | Path | None = None) -> None:
    """Render Subject Marks Entry, Updates, Grade Calculation, and Semester Results."""
    st.title("Marks Management")
    st.caption(
        "Enter and update examination marks, calculate grades and semester summaries, "
        "and visualize subject-wise performance."
    )

    students = get_all_students(data_dir=data_dir)
    if not students:
        st.info("Register students in **Student Management** (or load sample data) before entering marks.")
        return

    student_options = {format_student_option(s): s for s in students}
    subject_choices = get_subject_choices(include_custom=True)

    tab_entry, tab_student, tab_all = st.tabs(
        ["Enter / Update Marks", "Student Academic Performance", "All Results & Subject Charts"]
    )

    with tab_entry:
        st.subheader("Enter or Update Examination Marks")
        sel_label = st.selectbox("Select Student", list(student_options.keys()), key="marks_entry_student")
        sel_student = student_options[sel_label]
        sel_sid = sel_student["student_id"]

        sel_subject = st.selectbox("Select Subject", subject_choices, key="marks_entry_subject")
        is_custom = sel_subject == CUSTOM_SUBJECT_LABEL
        configured_max = (
            DEFAULT_MAX_MARKS if is_custom else get_subject_max_marks(sel_subject)
        )
        if not is_custom:
            st.caption(f"Configured maximum marks for **{sel_subject}**: `{configured_max:.1f}`")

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
        st.subheader("Student Marks & Semester Result")
        view_label = st.selectbox("Select Student", list(student_options.keys()), key="marks_view_student")
        view_student = student_options[view_label]
        view_sid = view_student["student_id"]

        sem_choice = st.selectbox(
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

            k1, k2, k3, k4 = st.columns(4)
            k1.metric(
                "Total Marks",
                f"{totals['total_marks_obtained']:.1f} / {totals['total_max_marks']:.1f}",
                border=True,
            )
            k2.metric("Overall Percentage", f"{overall_pct:.2f}%", border=True)
            k3.metric("Grade", overall_grade, border=True)
            k4.metric("Result Status", summary["result_status"], border=True)

            if records:
                df_marks = build_dataframe(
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
                st.dataframe(df_marks, width="stretch", hide_index=True)

                if summary["highest_subject"] and summary["lowest_subject"]:
                    b1, b2 = st.columns(2)
                    b1.info(
                        f"**Highest Subject:** {summary['highest_subject']['subject']} "
                        f"({summary['highest_subject']['percentage']:.2f}%)"
                    )
                    b2.info(
                        f"**Lowest Subject:** {summary['lowest_subject']['subject']} "
                        f"({summary['lowest_subject']['percentage']:.2f}%)"
                    )
                render_chart(plot_student_subject_marks(records, pass_percentage=PASS_PERCENTAGE))
            else:
                st.info(f"No marks recorded yet for {view_student['full_name']} in Semester {summary['semester']}.")
        except Exception as exc:
            display_backend_error(exc)

    with tab_all:
        st.subheader("All Semester Results & Subject Performance")
        try:
            all_results = get_all_semester_results(data_dir=data_dir)
            subject_stats = get_subject_statistics(data_dir=data_dir)

            if all_results:
                df_res = build_dataframe(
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
                )
                st.dataframe(df_res, width="stretch", hide_index=True)
            else:
                st.info("No semester results available.")

            st.subheader("Subject-wise Performance Chart")
            if subject_stats:
                render_chart(plot_subject_performance(subject_stats, pass_percentage=PASS_PERCENTAGE))
            else:
                st.info("No subject marks available for visualization.")
        except Exception as exc:
            display_backend_error(exc)


# ---------------------------------------------------------------------------
# E. Academic Analytics
# ---------------------------------------------------------------------------
def render_academic_analytics(threshold: float, *, data_dir: str | Path | None = None) -> None:
    """Render Cohort Overview, Subject Analytics, Leaderboards, At-Risk, and Comparison Charts."""
    st.title("Academic Analytics")
    st.caption(
        "Descriptive performance analytics powered by Pandas, NumPy, and Matplotlib across "
        "courses, semesters, subjects, and attendance cohorts."
    )

    all_students = get_all_students(data_dir=data_dir)
    if not all_students:
        st.info("No student records found yet. Add students or load sample data to view analytics.")
        return

    courses = sorted({s["course"] for s in all_students})
    semesters = sorted({s["semester"] for s in all_students})
    sections = sorted({s["section"] for s in all_students})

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

    st.subheader("Class Performance Overview")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Students in Cohort", overview["total_students"], border=True)
    m2.metric("Mean Marks %", f"{overview['average_marks_percentage']:.2f}%", border=True)
    m3.metric("Median Marks %", f"{overview['median_marks_percentage']:.2f}%", border=True)
    m4.metric("Pass Rate", f"{overview['pass_rate']:.2f}%", border=True)

    m5, m6, m7, m8 = st.columns(4)
    m5.metric("Highest Marks %", f"{overview['highest_marks_percentage']:.2f}%", border=True)
    m6.metric("Lowest Marks %", f"{overview['lowest_marks_percentage']:.2f}%", border=True)
    m7.metric("Std. Deviation", f"{overview['std_marks_percentage']:.2f}%", border=True)
    m8.metric("Avg. Attendance %", f"{overview['average_attendance_percentage']:.2f}%", border=True)

    st.divider()
    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("Grade Distribution")
        if overview["grade_distribution"]:
            render_chart(plot_grade_distribution(overview["grade_distribution"]))
        else:
            st.info("No grades recorded for the selected cohort.")
    with c_right:
        st.subheader("Course & Semester Distribution")
        if course_dist:
            render_chart(plot_course_distribution(course_dist))
        else:
            st.info("No enrollment data available.")

    st.divider()
    st.subheader("Subject-wise Analytics")
    if subject_summary:
        render_chart(plot_subject_performance(subject_summary, pass_percentage=marks_risk_limit))
        st.dataframe(
            build_dataframe(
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
            ),
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No subject-wise marks exist for the selected cohort filters.")

    st.divider()
    st.subheader("Attendance vs. Academic Performance Comparison")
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
        if corr is not None:
            st.caption(
                f"Paired students with both attendance and marks: **{len(comparison)}** | "
                f"Descriptive Pearson correlation ($r$): **{corr:+.3f}**"
            )
        render_chart(
            plot_attendance_vs_marks(
                comparison,
                attendance_threshold=threshold,
                marks_threshold=marks_risk_limit,
            )
        )
    else:
        st.info("Need students with both attendance and marks records to render the comparison chart.")

    st.divider()
    col_top, col_risk = st.columns(2)
    with col_top:
        st.subheader("Top Performers")
        if top_performers:
            st.dataframe(
                build_dataframe(
                    top_performers,
                    {
                        "rank": "Rank",
                        "student_id": "Student ID",
                        "full_name": "Full Name",
                        "percentage": "Percentage (%)",
                        "grade": "Grade",
                    },
                ),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No graded students in this cohort.")

    with col_risk:
        st.subheader("At-Risk Students")
        if at_risk:
            risk_rows = [{**item, "reasons": "; ".join(item["risk_reasons"])} for item in at_risk]
            st.dataframe(
                build_dataframe(
                    risk_rows,
                    {
                        "student_id": "Student ID",
                        "full_name": "Full Name",
                        "attendance_percentage": "Attendance (%)",
                        "marks_percentage": "Marks (%)",
                        "reasons": "Risk Factors",
                    },
                ),
                width="stretch",
                hide_index=True,
            )
        else:
            st.success("No at-risk students identified for the selected filters.")


# ---------------------------------------------------------------------------
# F. Reports and Exports
# ---------------------------------------------------------------------------
def render_reports_and_exports(threshold: float, *, data_dir: str | Path | None = None) -> None:
    """Render Individual Academic Report Generation and Formula-Safe CSV Exports."""
    st.title("Reports & Exports")
    st.caption(
        "Generate individual student academic reports and download formula-safe CSV exports "
        "powered by `utils/reports.py`."
    )

    students = get_all_students(data_dir=data_dir)
    if not students:
        st.info("No records available to export yet. Register students or load sample data first.")
        return

    st.subheader("1. Individual Student Academic Report Card")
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
        report_text = format_student_report_text(report)
        st.code(report_text, language="text")

        dl1, dl2 = st.columns(2)
        dl1.download_button(
            label="Download Report Card (.txt)",
            data=report_text,
            file_name=f"{rep_sid}_sem{report['academics']['semester']}_report.txt",
            mime="text/plain",
            width="stretch",
            key="dl_student_report_txt",
        )
        subject_rows = report["academics"]["subjects"]
        if subject_rows:
            dl2.download_button(
                label="Download Student Marks (.csv)",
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

    st.divider()
    st.subheader("2. Bulk CSV Data Exports")
    st.caption("All CSV exports apply spreadsheet formula neutralization (`sanitize_formulas=True`).")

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

    export_specs: list[tuple[str, str, list[dict[str, Any]], str, str]] = [
        ("Student Records", f"{len(students)} student(s)", students, "edutrack_students.csv", "dl_all_students"),
        (
            "Attendance Records",
            f"{len(attendance_records)} record(s)",
            attendance_records,
            "edutrack_attendance_records.csv",
            "dl_all_attendance",
        ),
        (
            "Attendance Summary",
            f"{len(attendance_summary)} student(s)",
            attendance_summary,
            "edutrack_attendance_summary.csv",
            "dl_att_summary",
        ),
        (
            "Attendance Shortages",
            f"{len(attendance_shortages)} student(s) < {threshold:.1f}%",
            attendance_shortages,
            "edutrack_attendance_shortages.csv",
            "dl_att_shortages",
        ),
        (
            "Subject Marks Records",
            f"{len(marks_records)} entry/entries",
            marks_records,
            "edutrack_marks_records.csv",
            "dl_all_marks",
        ),
        (
            "Semester Results Summary",
            f"{len(semester_results)} student(s)",
            semester_results,
            "edutrack_semester_results.csv",
            "dl_sem_results",
        ),
        (
            "Subject Analytics",
            f"{len(subject_stats)} subject(s)",
            subject_stats,
            "edutrack_subject_analytics.csv",
            "dl_subj_analytics",
        ),
        (
            "At-Risk Students",
            f"{len(at_risk_rows)} student(s)",
            at_risk_rows,
            "edutrack_at_risk_students.csv",
            "dl_at_risk",
        ),
    ]

    for idx in range(0, len(export_specs), 2):
        cols = st.columns(2)
        for col, (title, subtitle, rows, filename, key) in zip(cols, export_specs[idx : idx + 2]):
            with col:
                with st.container(border=True):
                    st.markdown(f"**{title}**")
                    st.caption(subtitle)
                    if rows:
                        with st.expander(f"Preview {title}", expanded=False):
                            st.dataframe(build_dataframe(rows), width="stretch", hide_index=True)
                        st.download_button(
                            label=f"Download {filename}",
                            data=report_rows_to_csv_string(rows),
                            file_name=filename,
                            mime="text/csv",
                            width="stretch",
                            key=key,
                        )
                    else:
                        st.caption("No records available for this export.")
