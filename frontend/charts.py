"""Matplotlib visualization builders styled with the EduTrack Pro blue-violet palette."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import numpy as np
import streamlit as st

from backend.config import DEFAULT_ATTENDANCE_THRESHOLD, PASS_PERCENTAGE

PRIMARY_BLUE = "#2563EB"
INDIGO_ACCENT = "#4F46E5"
VIOLET_ACCENT = "#7C3AED"
ACCENT_TEAL = "#0D9488"
SUCCESS_GREEN = "#059669"
WARNING_AMBER = "#D97706"
ALERT_RED = "#DC2626"
TEXT_DARK = "#0F172A"
SLATE_TEXT = "#475569"
GRID_COLOR = "#E2E8F0"
SPINE_COLOR = "#CBD5E1"

GRADE_ORDER: tuple[str, ...] = ("A+", "A", "B+", "B", "C", "D", "F")
GRADE_COLORS: dict[str, str] = {
    "A+": "#059669",
    "A": "#2563EB",
    "B+": "#4F46E5",
    "B": "#7C3AED",
    "C": "#D97706",
    "D": "#EA580C",
    "F": "#DC2626",
}


def _new_figure(figsize: tuple[float, float]) -> tuple[Figure, Any]:
    fig, ax = plt.subplots(figsize=figsize, dpi=140)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    return fig, ax


def _style_axis(ax: Any, *, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(SPINE_COLOR)
    ax.spines["bottom"].set_color(SPINE_COLOR)
    ax.tick_params(colors=SLATE_TEXT, labelsize=8.8)
    ax.grid(axis=grid_axis, linestyle="--", alpha=0.65, color=GRID_COLOR, linewidth=0.8)
    ax.set_axisbelow(True)


def render_chart(fig: Figure) -> None:
    """Render a Matplotlib figure in Streamlit and close it immediately to prevent leaks."""
    try:
        st.pyplot(fig, width="stretch")
    finally:
        plt.close(fig)


def plot_subject_performance(
    subject_stats: Sequence[Mapping[str, Any]],
    *,
    pass_percentage: float = PASS_PERCENTAGE,
) -> Figure:
    """Horizontal bar chart of average percentage per subject with pass reference line."""
    fig, ax = _new_figure((7.0, max(3.3, 0.55 * len(subject_stats) + 1.35)))
    subjects = [str(item["subject"]) for item in subject_stats]
    averages = [float(item["average_percentage"]) for item in subject_stats]
    colors = [
        PRIMARY_BLUE if pct >= 75.0 else (VIOLET_ACCENT if pct >= pass_percentage else ALERT_RED)
        for pct in averages
    ]

    y_pos = np.arange(len(subjects))
    bars = ax.barh(y_pos, averages, color=colors, height=0.56, edgecolor="none")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(subjects)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.set_xlabel("Average Score (%)", color=SLATE_TEXT, fontsize=9)
    ax.axvline(
        pass_percentage,
        color=WARNING_AMBER,
        linestyle="--",
        linewidth=1.35,
        label=f"Pass mark ({pass_percentage:.0f}%)",
    )
    for bar, val in zip(bars, averages):
        ax.text(
            min(val + 1.6, 103.5),
            bar.get_y() + bar.get_height() / 2,
            f"{val:.1f}%",
            va="center",
            fontsize=8.6,
            fontweight="bold",
            color=TEXT_DARK,
        )
    ax.legend(loc="lower right", frameon=True, facecolor="#F8FAFC", edgecolor=GRID_COLOR, fontsize=8.3)
    _style_axis(ax, grid_axis="x")
    fig.tight_layout()
    return fig


def plot_attendance_trend(
    trend_rows: Sequence[Mapping[str, Any]],
    *,
    threshold: float = DEFAULT_ATTENDANCE_THRESHOLD,
) -> Figure:
    """Line and shaded area chart of daily cohort attendance percentage over recorded dates."""
    fig, ax = _new_figure((7.0, 3.55))
    dates = [str(row["date"]) for row in trend_rows]
    pcts = [float(row["attendance_percentage"]) for row in trend_rows]
    x_pos = np.arange(len(dates))

    ax.plot(
        x_pos,
        pcts,
        color=INDIGO_ACCENT,
        linewidth=2.3,
        marker="o",
        markersize=6,
        markerfacecolor=PRIMARY_BLUE,
        markeredgecolor="#FFFFFF",
        markeredgewidth=1.4,
        label="Daily Attendance %",
    )
    ax.fill_between(x_pos, pcts, 0, color=PRIMARY_BLUE, alpha=0.1)
    ax.axhline(
        threshold,
        color=WARNING_AMBER,
        linestyle="--",
        linewidth=1.35,
        label=f"Threshold ({threshold:.0f}%)",
    )
    for x, val in zip(x_pos, pcts):
        ax.annotate(
            f"{val:.0f}%",
            (x, val),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=8.2,
            fontweight="bold",
            color=TEXT_DARK,
        )

    ax.set_xticks(x_pos)
    ax.set_xticklabels(dates, rotation=22 if len(dates) > 5 else 0, ha="right" if len(dates) > 5 else "center")
    ax.set_ylim(0, 112)
    ax.set_ylabel("Attendance (%)", color=SLATE_TEXT, fontsize=9)
    ax.legend(loc="lower right", frameon=True, facecolor="#F8FAFC", edgecolor=GRID_COLOR, fontsize=8.3)
    _style_axis(ax, grid_axis="y")
    fig.tight_layout()
    return fig


def plot_attendance_overview(
    student_summaries: Sequence[Mapping[str, Any]],
    *,
    threshold: float = DEFAULT_ATTENDANCE_THRESHOLD,
) -> Figure:
    """Horizontal bar chart of student attendance percentages with shortage threshold line."""
    recorded = [item for item in student_summaries if item.get("total_classes", 0) > 0]
    fig, ax = _new_figure((7.0, max(3.3, 0.52 * len(recorded) + 1.35)))

    labels = [f"{item['student_id']} ({item['full_name'].split()[0]})" for item in recorded]
    values = [float(item["attendance_percentage"]) for item in recorded]
    colors = [ALERT_RED if pct < threshold else INDIGO_ACCENT for pct in values]

    y_pos = np.arange(len(labels))
    bars = ax.barh(y_pos, values, color=colors, height=0.56)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 112)
    ax.set_xlabel("Attendance (%)", color=SLATE_TEXT, fontsize=9)
    ax.axvline(
        threshold,
        color=WARNING_AMBER,
        linestyle="--",
        linewidth=1.35,
        label=f"Threshold ({threshold:.0f}%)",
    )
    for bar, val in zip(bars, values):
        ax.text(
            min(val + 1.6, 104),
            bar.get_y() + bar.get_height() / 2,
            f"{val:.1f}%",
            va="center",
            fontsize=8.6,
            fontweight="bold",
            color=TEXT_DARK,
        )
    ax.legend(loc="lower right", frameon=True, facecolor="#F8FAFC", edgecolor=GRID_COLOR, fontsize=8.3)
    _style_axis(ax, grid_axis="x")
    fig.tight_layout()
    return fig


def plot_attendance_split(total_present: int, total_absent: int) -> Figure:
    """Clean vertical bar chart comparing total Present vs Absent class records."""
    fig, ax = _new_figure((5.5, 3.45))
    categories = ["Present", "Absent"]
    counts = [int(total_present), int(total_absent)]
    colors = [SUCCESS_GREEN, ALERT_RED]
    bars = ax.bar(categories, counts, color=colors, width=0.44)
    ax.set_ylabel("Number of Records", color=SLATE_TEXT, fontsize=9)
    max_val = max(counts) if counts else 1
    ax.set_ylim(0, max(max_val * 1.22, 1))
    for bar, count in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            count + max_val * 0.035,
            str(count),
            ha="center",
            fontsize=9.5,
            fontweight="bold",
            color=TEXT_DARK,
        )
    _style_axis(ax, grid_axis="y")
    fig.tight_layout()
    return fig


def plot_student_subject_marks(
    marks_records: Sequence[Mapping[str, Any]],
    *,
    pass_percentage: float = PASS_PERCENTAGE,
) -> Figure:
    """Horizontal bar chart showing one student's percentage across recorded subjects."""
    fig, ax = _new_figure((7.0, max(3.2, 0.52 * len(marks_records) + 1.3)))
    labels = [f"{item['subject']} (S{item['semester']})" for item in marks_records]
    pcts = [float(item["percentage"]) for item in marks_records]
    colors = [
        PRIMARY_BLUE if pct >= 75.0 else (VIOLET_ACCENT if pct >= pass_percentage else ALERT_RED)
        for pct in pcts
    ]

    y_pos = np.arange(len(labels))
    bars = ax.barh(y_pos, pcts, color=colors, height=0.54)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 114)
    ax.set_xlabel("Score Percentage (%)", color=SLATE_TEXT, fontsize=9)
    ax.axvline(pass_percentage, color=WARNING_AMBER, linestyle="--", linewidth=1.25)
    for bar, item in zip(bars, marks_records):
        ax.text(
            min(float(item["percentage"]) + 1.6, 102),
            bar.get_y() + bar.get_height() / 2,
            f"{item['percentage']:.1f}% ({item['grade']})",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color=TEXT_DARK,
        )
    _style_axis(ax, grid_axis="x")
    fig.tight_layout()
    return fig


def plot_grade_distribution(grade_distribution: Mapping[str, int]) -> Figure:
    """Vertical bar chart showing student counts per letter grade with semantic colors."""
    fig, ax = _new_figure((6.2, 3.55))
    ordered_grades = [g for g in GRADE_ORDER if g in grade_distribution]
    extra_grades = [g for g in grade_distribution if g not in GRADE_ORDER]
    labels = ordered_grades + sorted(extra_grades)
    counts = [int(grade_distribution[g]) for g in labels]
    colors = [GRADE_COLORS.get(g, PRIMARY_BLUE) for g in labels]

    bars = ax.bar(labels, counts, color=colors, width=0.5)
    ax.set_xlabel("Grade", color=SLATE_TEXT, fontsize=9)
    ax.set_ylabel("Students", color=SLATE_TEXT, fontsize=9)
    max_val = max(counts) if counts else 1
    ax.set_ylim(0, max(max_val + 1, 2))
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    for bar, count in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            count + 0.09,
            str(count),
            ha="center",
            fontsize=9.2,
            fontweight="bold",
            color=TEXT_DARK,
        )
    _style_axis(ax, grid_axis="y")
    fig.tight_layout()
    return fig


def plot_course_distribution(course_distribution: Sequence[Mapping[str, Any]]) -> Figure:
    """Horizontal bar chart of student enrollment by course and semester."""
    fig, ax = _new_figure((6.8, max(3.2, 0.52 * len(course_distribution) + 1.3)))
    labels = [f"{item['course']} (Sem {item['semester']})" for item in course_distribution]
    counts = [int(item["student_count"]) for item in course_distribution]

    y_pos = np.arange(len(labels))
    palette = [PRIMARY_BLUE, VIOLET_ACCENT, INDIGO_ACCENT, ACCENT_TEAL]
    colors = [palette[i % len(palette)] for i in range(len(labels))]
    bars = ax.barh(y_pos, counts, color=colors, height=0.54)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    max_val = max(counts) if counts else 1
    ax.set_xlim(0, max_val + 1.2)
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.set_xlabel("Enrolled Students", color=SLATE_TEXT, fontsize=9)
    for bar, count in zip(bars, counts):
        ax.text(
            count + 0.12,
            bar.get_y() + bar.get_height() / 2,
            str(count),
            va="center",
            fontsize=9,
            fontweight="bold",
            color=TEXT_DARK,
        )
    _style_axis(ax, grid_axis="x")
    fig.tight_layout()
    return fig


def plot_attendance_vs_marks(
    comparison_rows: Sequence[Mapping[str, Any]],
    *,
    attendance_threshold: float = DEFAULT_ATTENDANCE_THRESHOLD,
    marks_threshold: float = PASS_PERCENTAGE,
) -> Figure:
    """Scatter plot comparing student attendance percentage against academic percentage."""
    fig, ax = _new_figure((7.2, 4.15))
    att = [float(row["attendance_percentage"]) for row in comparison_rows]
    marks = [float(row["marks_percentage"]) for row in comparison_rows]
    colors = [
        ALERT_RED if (a < attendance_threshold or m < marks_threshold) else PRIMARY_BLUE
        for a, m in zip(att, marks)
    ]

    ax.scatter(att, marks, c=colors, s=82, alpha=0.92, edgecolors="#FFFFFF", linewidths=1.2)
    for row in comparison_rows:
        ax.annotate(
            row["student_id"],
            (float(row["attendance_percentage"]), float(row["marks_percentage"])),
            textcoords="offset points",
            xytext=(6, 4),
            fontsize=8.2,
            color=SLATE_TEXT,
        )

    ax.axvline(
        attendance_threshold,
        color=WARNING_AMBER,
        linestyle="--",
        linewidth=1.3,
        label=f"Attendance threshold ({attendance_threshold:.0f}%)",
    )
    ax.axhline(
        marks_threshold,
        color=VIOLET_ACCENT,
        linestyle=":",
        linewidth=1.4,
        label=f"Marks threshold ({marks_threshold:.0f}%)",
    )
    ax.set_xlim(0, 106)
    ax.set_ylim(0, 106)
    ax.set_xlabel("Attendance Percentage (%)", color=SLATE_TEXT, fontsize=9)
    ax.set_ylabel("Academic Marks Percentage (%)", color=SLATE_TEXT, fontsize=9)
    ax.legend(loc="lower right", frameon=True, facecolor="#F8FAFC", edgecolor=GRID_COLOR, fontsize=8.3)
    _style_axis(ax, grid_axis="both")
    fig.tight_layout()
    return fig
