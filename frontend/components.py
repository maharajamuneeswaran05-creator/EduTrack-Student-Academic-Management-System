"""Reusable UI components for the EduTrack Pro Streamlit design system."""

from __future__ import annotations

from datetime import date
import html
from typing import Any, Mapping, Sequence

from matplotlib.figure import Figure
import streamlit as st

from backend.config import DEFAULT_ATTENDANCE_THRESHOLD
from backend.student import get_all_students
from frontend.charts import render_chart
from frontend.helpers import PAGES, build_dataframe, display_backend_error
from utils.storage import load_sample_data

PAGE_ICONS: dict[str, str] = {
    "Dashboard": "📊",
    "Student Management": "👥",
    "Attendance Management": "📅",
    "Marks Management": "📝",
    "Academic Analytics": "📈",
    "Reports & Exports": "📄",
}


def grade_tone(grade: str) -> str:
    """Map a letter grade to a semantic badge tone."""
    cleaned = str(grade).strip().upper()
    if cleaned in ("A+", "A"):
        return "success"
    if cleaned in ("B+", "B"):
        return "info"
    if cleaned in ("C", "D"):
        return "warning"
    if cleaned == "F":
        return "danger"
    return "neutral"


def status_badge_html(label: str, tone: str = "neutral") -> str:
    """Return an HTML-escaped pill badge span using EduTrack Pro styles."""
    allowed = {"success", "warning", "danger", "info", "violet", "neutral"}
    safe_tone = tone if tone in allowed else "neutral"
    return f'<span class="et-badge et-badge-{safe_tone}">{html.escape(str(label))}</span>'


def render_status_badges(badges: Sequence[tuple[str, str]]) -> None:
    """Render an inline row of semantic status badges."""
    if not badges:
        return
    pills = "".join(status_badge_html(label, tone) for label, tone in badges)
    st.markdown(f'<div class="et-badge-row">{pills}</div>', unsafe_allow_html=True)


def render_page_header(
    title: str,
    subtitle: str,
    *,
    eyebrow: str = "EDUTRACK PRO",
    badge_text: str | None = None,
    show_date: bool = False,
) -> None:
    """Render a consistent SaaS-style page header banner."""
    right_part = ""
    if show_date:
        today_str = date.today().strftime("%A, %B %d, %Y")
        right_part = f'<span class="et-date-pill">📅 {html.escape(today_str)}</span>'
    elif badge_text:
        right_part = status_badge_html(badge_text, "violet")

    st.markdown(
        f"""
        <div class="et-hero">
            <div class="et-hero-top">
                <span class="et-eyebrow">{html.escape(eyebrow)}</span>
                {right_part}
            </div>
            <div class="et-hero-title">{html.escape(title)}</div>
            <p class="et-hero-sub">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(
    title: str,
    subtitle: str | None = None,
    *,
    badge: tuple[str, str] | None = None,
) -> None:
    """Render a clean section title with optional subtitle and right-aligned pill badge."""
    badge_html = status_badge_html(badge[0], badge[1]) if badge else ""
    sub_html = f'<p class="et-sec-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f"""
        <div class="et-sec-hdr">
            <div>
                <h3 class="et-sec-title">{html.escape(title)}</h3>
                {sub_html}
            </div>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(items: Sequence[Mapping[str, Any]]) -> None:
    """Render a responsive horizontal row of elevated native Streamlit KPI cards."""
    if not items:
        return
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        col.metric(
            label=str(item["label"]),
            value=item["value"],
            delta=item.get("delta"),
            delta_color=item.get("delta_color", "normal"),
            help=item.get("help"),
            border=True,
        )


def render_empty_state(
    title: str,
    description: str,
    *,
    hint: str | None = None,
) -> None:
    """Render a crisp empty-state card when a dataset has no rows."""
    hint_html = f'<p class="et-empty-desc" style="margin-top:0.35rem;font-weight:600;">{html.escape(hint)}</p>' if hint else ""
    st.markdown(
        f"""
        <div class="et-empty">
            <div class="et-empty-title">{html.escape(title)}</div>
            <p class="et-empty-desc">{html.escape(description)}</p>
            {hint_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_warning_alert(title: str, message: str, *, danger: bool = False) -> None:
    """Render a structured warning or danger callout card."""
    extra_cls = " et-alert-danger" if danger else ""
    st.markdown(
        f"""
        <div class="et-alert{extra_cls}">
            <div class="et-alert-title">{html.escape(title)}</div>
            <p class="et-alert-body">{html.escape(message)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_chart_card(
    title: str,
    fig: Figure,
    *,
    subtitle: str | None = None,
    badge: tuple[str, str] | None = None,
    footer: str | None = None,
) -> None:
    """Render a Matplotlib chart inside an elevated white rounded card."""
    with st.container(border=True):
        render_section_header(title, subtitle, badge=badge)
        render_chart(fig)
        if footer:
            st.caption(footer)


def render_data_table(
    rows: Sequence[Mapping[str, Any]],
    column_labels: Mapping[str, str] | None = None,
    *,
    empty_title: str = "No records found",
    empty_message: str = "There are no rows to display for the current view.",
) -> None:
    """Render a standardized full-width table or an empty-state card."""
    if not rows:
        render_empty_state(empty_title, empty_message)
        return
    df = build_dataframe(rows, column_labels)
    st.dataframe(df, width="stretch", hide_index=True)


def request_navigation(target_page: str) -> None:
    """Safely schedule a navigation change before the sidebar radio instantiates on rerun."""
    if target_page in PAGES:
        st.session_state["pending_nav_page"] = target_page
        st.rerun()


def render_sidebar() -> tuple[str, float]:
    """Render the deep-navy EduTrack Pro sidebar with navigation, settings, and about info."""
    # Apply any deferred navigation from Dashboard quick-action buttons BEFORE widget creation.
    pending = st.session_state.pop("pending_nav_page", None)
    if pending in PAGES:
        st.session_state["nav_page"] = pending

    with st.sidebar:
        st.markdown(
            """
            <div class="et-brand">
                <div class="et-brand-row">
                    <span class="et-brand-icon">🎓</span>
                    <div>
                        <div class="et-brand-title">EduTrack <span class="et-pro-pill">PRO</span></div>
                    </div>
                </div>
                <div class="et-brand-sub">Academic Management Suite</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

        st.markdown('<div class="et-nav-label">Workspace</div>', unsafe_allow_html=True)
        page = st.radio(
            "Navigation",
            options=list(PAGES),
            format_func=lambda p: f"{PAGE_ICONS.get(p, '•')}  {p}",
            label_visibility="collapsed",
            key="nav_page",
        )

        st.divider()
        st.markdown('<div class="et-nav-label">Academic Rules</div>', unsafe_allow_html=True)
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
        st.markdown('<div class="et-nav-label">Data Workspace</div>', unsafe_allow_html=True)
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

        with st.expander("About EduTrack Pro", expanded=False):
            st.caption(
                "**EduTrack – Student Academic Management System**\n\n"
                "Course: Programming in Python (E1UA304C)\n\n"
                "Galgotias University (2026–2027)\n\n"
                "Runtime CSVs live in `data/` (never overwritten on startup); "
                "synthetic datasets live in `sample_data/`."
            )

    return page, float(threshold)
