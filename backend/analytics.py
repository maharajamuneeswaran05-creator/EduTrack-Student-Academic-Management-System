"""Descriptive academic analytics using Pandas and NumPy."""

from __future__ import annotations

import numbers
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from backend.attendance import get_attendance_summary
from backend.config import DEFAULT_ATTENDANCE_THRESHOLD, PASS_PERCENTAGE
from backend.exceptions import ValidationError
from backend.marks import GradingScale, get_all_semester_results, load_marks_dataframe
from backend.student import get_all_students
from backend.validation import (
    _is_bool,
    validate_percentage,
    validate_semester,
    validate_threshold,
)


def get_class_overview(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    attendance_threshold: float | None = None,
    grading_scale: GradingScale | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Return cohort-level attendance, marks, pass rate, and grade distribution metrics."""
    threshold = (
        validate_threshold(attendance_threshold)
        if attendance_threshold is not None
        else float(DEFAULT_ATTENDANCE_THRESHOLD)
    )
    students = get_all_students(
        course=course,
        semester=semester,
        section=section,
        sort_by="student_id",
        data_dir=data_dir,
    )
    student_ids = {s["student_id"].upper() for s in students}
    courses = sorted({s["course"] for s in students})

    att_overall = get_attendance_summary(threshold=threshold, data_dir=data_dir)
    cohort_att = [
        item for item in att_overall["students"] if item["student_id"].upper() in student_ids
    ]
    recorded_att = [item["attendance_percentage"] for item in cohort_att if item["total_classes"] > 0]
    avg_att = round(float(np.mean(recorded_att)), 2) if recorded_att else 0.0
    shortage_count = sum(1 for item in cohort_att if item["below_threshold"])

    sem_results = get_all_semester_results(
        semester=semester,
        course=course,
        section=section,
        grading_scale=grading_scale,
        data_dir=data_dir,
    )
    graded = [r for r in sem_results if r["subject_count"] > 0]
    percentages = np.array([r["percentage"] for r in graded], dtype=float)

    pass_count = sum(1 for r in graded if r["result_status"] == "Pass")
    fail_count = sum(1 for r in graded if r["result_status"] == "Fail")
    no_marks_count = len(sem_results) - len(graded)

    grade_distribution: dict[str, int] = {}
    for res in graded:
        grade_distribution[res["grade"]] = grade_distribution.get(res["grade"], 0) + 1

    return {
        "total_students": len(students),
        "courses_count": len(courses),
        "courses": courses,
        "attendance_threshold": threshold,
        "students_with_attendance": len(recorded_att),
        "average_attendance_percentage": avg_att,
        "attendance_shortage_count": shortage_count,
        "students_with_marks": len(graded),
        "average_marks_percentage": round(float(np.mean(percentages)), 2) if percentages.size else 0.0,
        "median_marks_percentage": round(float(np.median(percentages)), 2) if percentages.size else 0.0,
        "highest_marks_percentage": round(float(np.max(percentages)), 2) if percentages.size else 0.0,
        "lowest_marks_percentage": round(float(np.min(percentages)), 2) if percentages.size else 0.0,
        "std_marks_percentage": round(float(np.std(percentages)), 2) if percentages.size else 0.0,
        "pass_count": pass_count,
        "fail_count": fail_count,
        "no_marks_count": no_marks_count,
        "pass_rate": round((pass_count / len(graded)) * 100.0, 2) if graded else 0.0,
        "grade_distribution": grade_distribution,
    }


def get_dashboard_statistics(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    attendance_threshold: float | None = None,
    grading_scale: GradingScale | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Return high-level dashboard KPIs (alias-compatible interface for ``get_class_overview``)."""
    return get_class_overview(
        course=course,
        semester=semester,
        section=section,
        attendance_threshold=attendance_threshold,
        grading_scale=grading_scale,
        data_dir=data_dir,
    )


def get_subject_performance_summary(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    pass_percentage: float | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return per-subject average, median, min, max, standard deviation, and pass rate."""
    min_pass = (
        validate_percentage(pass_percentage, field="pass_percentage")
        if pass_percentage is not None
        else float(PASS_PERCENTAGE)
    )
    students = get_all_students(
        course=course,
        semester=semester,
        section=section,
        sort_by=None,
        data_dir=data_dir,
    )
    if not students:
        return []

    marks_df = load_marks_dataframe(data_dir=data_dir)
    if marks_df.empty:
        return []

    student_ids = {s["student_id"].upper() for s in students}
    filtered = marks_df[marks_df["student_id"].str.upper().isin(student_ids)].copy()
    if semester is not None:
        filtered = filtered[filtered["semester"] == validate_semester(semester)]
    if filtered.empty:
        return []

    filtered["percentage"] = (filtered["marks_obtained"] / filtered["max_marks"]) * 100.0
    summaries: list[dict[str, Any]] = []

    for subject_name, group in filtered.groupby("subject", sort=True):
        pct_vals = group["percentage"].to_numpy(dtype=float)
        marks_vals = group["marks_obtained"].to_numpy(dtype=float)
        passed = int(np.sum(pct_vals >= min_pass))
        count = int(len(group))
        summaries.append(
            {
                "subject": str(subject_name),
                "student_count": count,
                "average_marks": round(float(np.mean(marks_vals)), 2),
                "highest_marks": round(float(np.max(marks_vals)), 2),
                "lowest_marks": round(float(np.min(marks_vals)), 2),
                "max_marks": round(float(group["max_marks"].max()), 2),
                "average_percentage": round(float(np.mean(pct_vals)), 2),
                "median_percentage": round(float(np.median(pct_vals)), 2),
                "highest_percentage": round(float(np.max(pct_vals)), 2),
                "lowest_percentage": round(float(np.min(pct_vals)), 2),
                "std_percentage": round(float(np.std(pct_vals)), 2),
                "pass_count": passed,
                "pass_rate": round((passed / count) * 100.0, 2) if count else 0.0,
            }
        )

    return summaries


def get_subject_statistics(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    pass_percentage: float | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return subject-wise statistics (alias-compatible interface for ``get_subject_performance_summary``)."""
    return get_subject_performance_summary(
        course=course,
        semester=semester,
        section=section,
        pass_percentage=pass_percentage,
        data_dir=data_dir,
    )


def get_top_performers(
    limit: int = 5,
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    grading_scale: GradingScale | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return the top ``limit`` students with recorded marks, ranked by percentage."""
    if _is_bool(limit) or not isinstance(limit, numbers.Integral) or int(limit) < 1:
        raise ValidationError("'limit' must be a positive integer.", field="limit")
    top_n = int(limit)

    results = get_all_semester_results(
        semester=semester,
        course=course,
        section=section,
        grading_scale=grading_scale,
        data_dir=data_dir,
    )
    graded = [r for r in results if r["subject_count"] > 0][:top_n]
    return [
        {
            "rank": idx,
            "student_id": item["student_id"],
            "full_name": item["full_name"],
            "course": item["course"],
            "semester": item["semester"],
            "section": item["section"],
            "total_marks_obtained": item["total_marks_obtained"],
            "total_max_marks": item["total_max_marks"],
            "percentage": item["percentage"],
            "grade": item["grade"],
            "result_status": item["result_status"],
        }
        for idx, item in enumerate(graded, start=1)
    ]


def get_at_risk_students(
    *,
    attendance_threshold: float | None = None,
    marks_threshold: float | None = None,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return students with attendance shortage, low overall percentage, or failed subjects."""
    att_limit = (
        validate_threshold(attendance_threshold)
        if attendance_threshold is not None
        else float(DEFAULT_ATTENDANCE_THRESHOLD)
    )
    marks_limit = (
        validate_percentage(marks_threshold, field="marks_threshold")
        if marks_threshold is not None
        else float(PASS_PERCENTAGE)
    )

    students = get_all_students(
        course=course,
        semester=semester,
        section=section,
        sort_by="student_id",
        data_dir=data_dir,
    )
    att_by_id = {
        item["student_id"].upper(): item
        for item in get_attendance_summary(threshold=att_limit, data_dir=data_dir)["students"]
    }
    res_by_id = {
        item["student_id"].upper(): item
        for item in get_all_semester_results(
            semester=semester,
            course=course,
            section=section,
            pass_percentage=marks_limit,
            data_dir=data_dir,
        )
    }

    at_risk: list[dict[str, Any]] = []
    for student in students:
        sid_upper = student["student_id"].upper()
        att = att_by_id.get(sid_upper, {})
        res = res_by_id.get(sid_upper, {})

        reasons: list[str] = []
        if att.get("below_threshold", False):
            reasons.append(f"Attendance shortage ({att['attendance_percentage']}% < {att_limit}%)")
        if res.get("subject_count", 0) > 0:
            if res["percentage"] < marks_limit:
                reasons.append(f"Low overall percentage ({res['percentage']}% < {marks_limit}%)")
            if res["failed_subjects"]:
                reasons.append(f"Failed subject(s): {', '.join(res['failed_subjects'])}")

        if reasons:
            at_risk.append(
                {
                    "student_id": student["student_id"],
                    "full_name": student["full_name"],
                    "course": student["course"],
                    "semester": student["semester"],
                    "section": student["section"],
                    "attendance_percentage": att.get("attendance_percentage", 0.0),
                    "marks_percentage": res.get("percentage", 0.0),
                    "grade": res.get("grade", "N/A"),
                    "risk_reasons": reasons,
                }
            )

    at_risk.sort(key=lambda item: (-len(item["risk_reasons"]), item["student_id"]))
    return at_risk


def get_course_distribution(*, data_dir: str | Path | None = None) -> list[dict[str, Any]]:
    """Return student enrollment counts grouped by course and semester."""
    students = get_all_students(sort_by="student_id", data_dir=data_dir)
    if not students:
        return []

    grouped = (
        pd.DataFrame(students)
        .groupby(["course", "semester"], as_index=False)["student_id"]
        .count()
        .rename(columns={"student_id": "student_count"})
        .sort_values(by=["course", "semester"], ascending=[True, True])
    )
    return [
        {
            "course": str(row["course"]),
            "semester": int(row["semester"]),
            "student_count": int(row["student_count"]),
        }
        for _, row in grouped.iterrows()
    ]
