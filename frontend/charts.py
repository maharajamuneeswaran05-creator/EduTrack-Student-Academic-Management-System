"""Matplotlib visualization builders for the EduTrack Streamlit dashboard."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import numpy as np
import streamlit as st

from backend.config import DEFAULT_ATTENDANCE_THRESHOLD, PASS_PERCENTAGE

PRIMARY_BLUE = "#1E3A8A"
ACCENT_TEAL = "#0F766E"
SUCCESS_GREEN = "#15803D"
WARNING_AMBER = "#D97706"
ALERT_RED = "#DC2626"
SLATE_TEXT = "#334155"
GRID_COLOR = "#E2E8F0"

GRADE_ORDER: tuple[str, ...] = ("A+", "A", "B+", "B", "C", "D", "F")


def _style_axis(ax: Any, *, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors=SLATE_TEXT, labelsize=9)
    ax.grid(axis=grid_axis, linestyle="--", alpha=0.6, color=GRID_COLOR)
    ax.set_axisbelow(True)


def render_chart(fig: Figure) -> None:
    """Render a Matplotlib figure in Streamlit and close it to prevent memory leaks."""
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
    fig, ax = plt.subplots(figsize=(7.0, max(3.4, 0.55 * len(subject_stats) + 1.4)))
    subjects = [str(item["subject"]) for item in subject_stats]
    averages = [float(item["average_percentage"]) for item in subject_stats]
    colors = [PRIMARY_BLUE if pct >= pass_percentage else ALERT_RED for pct in averages]

    y_pos = np.arange(len(subjects))
    bars = ax.barh(y_pos, averages, color=colors, height=0.58)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(subjects)
    ax.invert_yaxis()
    ax.set_xlim(0, 108)
    ax.set_xlabel("Average Percentage (%)", color=SLATE_TEXT, fontsize=9)
    ax.set_title("Subject-wise Average Performance", fontsize=11, fontweight="bold", color="#0F172A")
    ax.axvline(
        pass_percentage,
        color=WARNING_AMBER,
        linestyle="--",
        linewidth=1.3,
        label=f"Pass mark ({pass_percentage:.0f}%)",
    )
    for bar, val in zip(bars, averages):
        ax.text(
            min(val + 1.5, 103),
            bar.get_y() + bar.get_height() / 2,
            f"{val:.1f}%",
            va="center",
            fontsize=8.5,
            color="#0F172A",
        )
    ax.legend(loc="lower right", frameon=True, fontsize=8.5)
    _style_axis(ax, grid_axis="x")
    fig.tight_layout()
    return fig


def plot_attendance_overview(
    student_summaries: Sequence[Mapping[str, Any]],
    *,
    threshold: float = DEFAULT_ATTENDANCE_THRESHOLD,
) -> Figure:
    """Bar chart of student attendance percentages with shortage threshold line."""
    recorded = [item for item in student_summaries if item.get("total_classes", 0) > 0]
    fig, ax = plt.subplots(figsize=(7.0, max(3.4, 0.5 * len(recorded) + 1.4)))

    labels = [f"{item['student_id']} ({item['full_name'].split()[0]})" for item in recorded]
    values = [float(item["attendance_percentage"]) for item in recorded]
    colors = [ALERT_RED if pct < threshold else ACCENT_TEAL for pct in values]

    y_pos = np.arange(len(labels))
    bars = ax.barh(y_pos, values, color=colors, height=0.58)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.set_xlabel("Attendance (%)", color=SLATE_TEXT, fontsize=9)
    ax.set_title("Student Attendance Overview", fontsize=11, fontweight="bold", color="#0F172A")
    ax.axvline(
        threshold,
        color=WARNING_AMBER,
        linestyle="--",
        linewidth=1.3,
        label=f"Threshold ({threshold:.0f}%)",
    )
    for bar, val in zip(bars, values):
        ax.text(
            min(val + 1.5, 104),
            bar.get_y() + bar.get_height() / 2,
            f"{val:.1f}%",
            va="center",
            fontsize=8.5,
            color="#0F172A",
        )
    ax.legend(loc="lower right", frameon=True, fontsize=8.5)
    _style_axis(ax, grid_axis="x")
    fig.tight_layout()
    return fig


def plot_attendance_split(total_present: int, total_absent: int) -> Figure:
    """Simple bar chart comparing total Present vs Absent class records."""
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    categories = ["Present", "Absent"]
    counts = [int(total_present), int(total_absent)]
    colors = [SUCCESS_GREEN, ALERT_RED]
    bars = ax.bar(categories, counts, color=colors, width=0.45)
    ax.set_ylabel("Number of Records", color=SLATE_TEXT, fontsize=9)
    ax.set_title("Present vs. Absent Records", fontsize=11, fontweight="bold", color="#0F172A")
    max_val = max(counts) if counts else 1
    ax.set_ylim(0, max(max_val * 1.2, 1))
    for bar, count in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            count + max_val * 0.03,
            str(count),
            ha="center",
            fontsize=9.5,
            fontweight="bold",
            color="#0F172A",
        )
    _style_axis(ax, grid_axis="y")
    fig.tight_layout()
    return fig


def plot_student_subject_marks(
    marks_records: Sequence[Mapping[str, Any]],
    *,
    pass_percentage: float = PASS_PERCENTAGE,
) -> Figure:
    """Bar chart showing one student's percentage across recorded subjects."""
    fig, ax = plt.subplots(figsize=(7.0, max(3.2, 0.5 * len(marks_records) + 1.3)))
    labels = [f"{item['subject']} (S{item['semester']})" for item in marks_records]
    pcts = [float(item["percentage"]) for item in marks_records]
    colors = [PRIMARY_BLUE if pct >= pass_percentage else ALERT_RED for pct in pcts]

    y_pos = np.arange(len(labels))
    bars = ax.barh(y_pos, pcts, color=colors, height=0.55)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.set_xlabel("Score Percentage (%)", color=SLATE_TEXT, fontsize=9)
    ax.set_title("Subject-wise Score Breakdown", fontsize=11, fontweight="bold", color="#0F172A")
    ax.axvline(pass_percentage, color=WARNING_AMBER, linestyle="--", linewidth=1.2)
    for bar, item in zip(bars, marks_records):
        ax.text(
            min(float(item["percentage"]) + 1.5, 102),
            bar.get_y() + bar.get_height() / 2,
            f"{item['percentage']:.1f}% ({item['grade']})",
            va="center",
            fontsize=8.5,
            color="#0F172A",
        )
    _style_axis(ax, grid_axis="x")
    fig.tight_layout()
    return fig


def plot_grade_distribution(grade_distribution: Mapping[str, int]) -> Figure:
    """Vertical bar chart showing student counts per letter grade."""
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    ordered_grades = [g for g in GRADE_ORDER if g in grade_distribution]
    extra_grades = [g for g in grade_distribution if g not in GRADE_ORDER]
    labels = ordered_grades + sorted(extra_grades)
    counts = [int(grade_distribution[g]) for g in labels]
    colors = [ALERT_RED if g == "F" else PRIMARY_BLUE for g in labels]

    bars = ax.bar(labels, counts, color=colors, width=0.52)
    ax.set_xlabel("Grade", color=SLATE_TEXT, fontsize=9)
    ax.set_ylabel("Students", color=SLATE_TEXT, fontsize=9)
    ax.set_title("Grade Distribution", fontsize=11, fontweight="bold", color="#0F172A")
    max_val = max(counts) if counts else 1
    ax.set_ylim(0, max(max_val + 1, 2))
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    for bar, count in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            count + 0.08,
            str(count),
            ha="center",
            fontsize=9,
            fontweight="bold",
            color="#0F172A",
        )
    _style_axis(ax, grid_axis="y")
    fig.tight_layout()
    return fig


def plot_course_distribution(course_distribution: Sequence[Mapping[str, Any]]) -> Figure:
    """Horizontal bar chart of student enrollment by course and semester."""
    fig, ax = plt.subplots(figsize=(6.5, max(3.2, 0.5 * len(course_distribution) + 1.3)))
    labels = [f"{item['course']} (Sem {item['semester']})" for item in course_distribution]
    counts = [int(item["student_count"]) for item in course_distribution]

    y_pos = np.arange(len(labels))
    bars = ax.barh(y_pos, counts, color=ACCENT_TEAL, height=0.55)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    max_val = max(counts) if counts else 1
    ax.set_xlim(0, max_val + 1.2)
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.set_xlabel("Enrolled Students", color=SLATE_TEXT, fontsize=9)
    ax.set_title("Enrollment by Course & Semester", fontsize=11, fontweight="bold", color="#0F172A")
    for bar, count in zip(bars, counts):
        ax.text(
            count + 0.1,
            bar.get_y() + bar.get_height() / 2,
            str(count),
            va="center",
            fontsize=9,
            color="#0F172A",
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
    fig, ax = plt.subplots(figsize=(7.0, 4.2))
    att = [float(row["attendance_percentage"]) for row in comparison_rows]
    marks = [float(row["marks_percentage"]) for row in comparison_rows]
    colors = [
        ALERT_RED
        if (a < attendance_threshold or m < marks_threshold)
        else PRIMARY_BLUE
        for a, m in zip(att, marks)
    ]

    ax.scatter(att, marks, c=colors, s=70, alpha=0.9, edgecolors="#FFFFFF", linewidths=0.8)
    for row in comparison_rows:
        ax.annotate(
            row["student_id"],
            (float(row["attendance_percentage"]), float(row["marks_percentage"])),
            textcoords="offset points",
            xytext=(5, 4),
            fontsize=8,
            color=SLATE_TEXT,
        )

    ax.axvline(
        attendance_threshold,
        color=WARNING_AMBER,
        linestyle="--",
        linewidth=1.2,
        label=f"Attendance threshold ({attendance_threshold:.0f}%)",
    )
    ax.axhline(
        marks_threshold,
        color=ALERT_RED,
        linestyle=":",
        linewidth=1.2,
        label=f"Marks threshold ({marks_threshold:.0f}%)",
    )
    ax.set_xlim(0, 105)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Attendance Percentage (%)", color=SLATE_TEXT, fontsize=9)
    ax.set_ylabel("Academic Marks Percentage (%)", color=SLATE_TEXT, fontsize=9)
    ax.set_title("Attendance vs. Academic Performance", fontsize=11, fontweight="bold", color="#0F172A")
    ax.legend(loc="lower right", frameon=True, fontsize=8)
    _style_axis(ax, grid_axis="both")
    fig.tight_layout()
    return fig
