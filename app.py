"""EduTrack — Student Academic Management System (Member 2 Streamlit Frontend).

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import DEFAULT_ATTENDANCE_THRESHOLD, configure_logging
from backend.student import get_all_students
from frontend.helpers import PAGES, display_backend_error
from frontend.pages import (
    render_academic_analytics,
    render_attendance_management,
    render_dashboard,
    render_marks_management,
    render_reports_and_exports,
    render_student_management,
)
from utils.storage import initialize_data_files, load_sample_data


def _render_flash_message() -> None:
    """Display and clear any pending feedback message from the previous action."""
    flash = st.session_state.pop("flash_message", None)
    if not flash:
        return
    level, message = flash
    if level == "success":
        st.success(message)
    elif level == "warning":
        st.warning(message)
    elif level == "error":
        st.error(message)
    else:
        st.info(message)


def _render_sidebar() -> tuple[str, float]:
    """Render sidebar navigation, attendance threshold control, and safe sample-data loader."""
    with st.sidebar:
        st.title("EduTrack")
        st.caption("Student Academic Management System")
        st.divider()

        page = st.radio(
            "Navigation",
            options=list(PAGES),
            key="nav_page",
        )

        st.divider()
        threshold = st.number_input(
            "Attendance Threshold (%)",
            min_value=0.0,
            max_value=100.0,
            value=float(DEFAULT_ATTENDANCE_THRESHOLD),
            step=5.0,
            help="Minimum attendance percentage before flagging a shortage alert.",
            key="sidebar_attendance_threshold",
        )

        st.divider()
        st.subheader("Data Setup")
        try:
            student_count = len(get_all_students())
            st.caption(f"Active runtime records: **{student_count}** student(s)")
        except Exception as exc:
            display_backend_error(exc)

        if st.button("Load Sample Data", width="stretch", key="sidebar_load_sample_btn"):
            try:
                copied = load_sample_data(overwrite=False)
                if copied:
                    st.session_state["flash_message"] = (
                        "success",
                        "Loaded synthetic sample datasets from sample_data/ into data/.",
                    )
                else:
                    st.session_state["flash_message"] = (
                        "info",
                        "Existing runtime data detected — sample data was not loaded so your records stay safe.",
                    )
                st.rerun()
            except Exception as exc:
                display_backend_error(exc)

        st.caption(
            "Runtime CSVs are stored in `data/` (never overwritten on startup). "
            "Bundled synthetic datasets live in `sample_data/`."
        )

    return page, float(threshold)


def main() -> None:
    """Configure Streamlit and dispatch the active EduTrack dashboard page."""
    st.set_page_config(
        page_title="EduTrack — Student Academic Management System",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    configure_logging()

    # Initialize missing runtime CSV files with valid headers without overwriting existing data.
    try:
        initialize_data_files()
    except Exception as exc:
        display_backend_error(exc)
        return

    page, threshold = _render_sidebar()
    _render_flash_message()

    try:
        if page == "Dashboard":
            render_dashboard(threshold)
        elif page == "Student Management":
            render_student_management()
        elif page == "Attendance Management":
            render_attendance_management(threshold)
        elif page == "Marks Management":
            render_marks_management()
        elif page == "Academic Analytics":
            render_academic_analytics(threshold)
        elif page == "Reports & Exports":
            render_reports_and_exports(threshold)
    except Exception as exc:
        display_backend_error(exc)


if __name__ == "__main__":
    main()
