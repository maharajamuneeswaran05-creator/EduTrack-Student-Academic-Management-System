"""EduTrack Pro — Student Academic Management System (Streamlit Frontend).

Run locally with:
    py -m streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import configure_logging
from frontend.components import render_sidebar
from frontend.helpers import display_backend_error
from frontend.pages import (
    render_academic_analytics,
    render_attendance_management,
    render_dashboard,
    render_marks_management,
    render_reports_and_exports,
    render_student_management,
)
from frontend.theme import inject_pro_theme
from utils.storage import initialize_data_files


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


def main() -> None:
    """Configure EduTrack Pro styling, initialize safe storage, and render active page."""
    st.set_page_config(
        page_title="EduTrack Pro — Student Academic Management System",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_pro_theme()
    configure_logging()

    # Create missing runtime CSV files with valid headers without overwriting existing records.
    try:
        initialize_data_files()
    except Exception as exc:
        display_backend_error(exc)
        return

    page, threshold = render_sidebar()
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
