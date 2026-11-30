"""Student academic report generation and text/CSV export helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import pandas as pd

from backend.attendance import get_attendance_summary
from backend.config import (
    ATTENDANCE_FILENAME,
    BASE_DIR,
    DEFAULT_ATTENDANCE_THRESHOLD,
    MARKS_FILENAME,
    SAMPLE_DATA_DIR,
    STUDENTS_FILENAME,
    get_data_path,
    get_logger,
)
from backend.exceptions import ValidationError
from backend.marks import GradingScale, get_semester_result_summary
from backend.student import get_student_by_id
from utils.storage import write_csv_safe

logger = get_logger("reports")
_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_csv_cell(value: Any) -> Any:
    """Neutralize leading spreadsheet formula characters in exported string cells (CWE-1236)."""
    if isinstance(value, str) and value and value[0] in _CSV_FORMULA_PREFIXES:
        return "'" + value
    return value


def generate_student_academic_report(
    student_id: str,
    *,
    semester: int | None = None,
    attendance_threshold: float | None = None,
    grading_scale: GradingScale | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Generate a consolidated academic report combining profile, attendance, and semester marks."""
    student = get_student_by_id(student_id, data_dir=data_dir)
    threshold = (
        DEFAULT_ATTENDANCE_THRESHOLD if attendance_threshold is None else attendance_threshold
    )
    attendance = get_attendance_summary(
        student["student_id"],
        threshold=threshold,
        data_dir=data_dir,
    )
    academics = get_semester_result_summary(
        student["student_id"],
        semester=semester,
        grading_scale=grading_scale,
        data_dir=data_dir,
    )

    if attendance["total_classes"] == 0:
        attendance_status = "No Records"
    elif attendance["below_threshold"]:
        attendance_status = "Shortage"
    else:
        attendance_status = "Satisfactory"

    academic_status = academics["result_status"]
    remarks: list[str] = []

    if attendance_status == "Shortage":
        remarks.append(
            f"Attendance ({attendance['attendance_percentage']}%) is below the "
            f"{attendance['threshold']}% requirement."
        )
    elif attendance_status == "No Records":
        remarks.append("No attendance records logged yet.")
    else:
        remarks.append(f"Attendance is satisfactory ({attendance['attendance_percentage']}%).")

    if academic_status == "Pass":
        remarks.append(
            f"Passed Semester {academics['semester']} with {academics['percentage']}% "
            f"(Grade {academics['grade']})."
        )
    elif academic_status == "Fail":
        failed = ", ".join(academics["failed_subjects"]) or "overall percentage"
        remarks.append(
            f"Academic intervention needed in Semester {academics['semester']} "
            f"(Score: {academics['percentage']}%, Grade: {academics['grade']}; failed: {failed})."
        )
    else:
        remarks.append(f"No marks recorded yet for Semester {academics['semester']}.")

    report = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "student": student,
        "attendance": attendance,
        "academics": academics,
        "standing": {
            "attendance_status": attendance_status,
            "academic_status": academic_status,
            "overall_remarks": " ".join(remarks),
        },
    }
    logger.info("Generated academic report for student '%s'", student["student_id"])
    return report


def format_student_report_text(report: Mapping[str, Any]) -> str:
    """Render a student academic report dictionary as formatted plain text."""
    for key in ("student", "attendance", "academics", "standing"):
        if key not in report:
            raise ValidationError(f"Invalid report dictionary: missing '{key}' section.", field=key)

    student = report["student"]
    att = report["attendance"]
    acad = report["academics"]
    standing = report["standing"]

    lines = [
        "=" * 64,
        "EDUTRACK - STUDENT ACADEMIC REPORT",
        "=" * 64,
        f"Generated At   : {report.get('generated_at', 'N/A')}",
        "",
        "STUDENT PROFILE",
        "-" * 64,
        f"Student ID     : {student['student_id']}",
        f"Full Name      : {student['full_name']}",
        f"Email          : {student['email']}",
        f"Phone Number   : {student['phone_number']}",
        f"Course         : {student['course']}",
        f"Semester       : {student['semester']} | Section: {student['section']}",
        f"Admission Date : {student['admission_date']}",
        "",
        "ATTENDANCE SUMMARY",
        "-" * 64,
        f"Present / Total: {att['present_classes']} / {att['total_classes']} "
        f"(Absent: {att['absent_classes']})",
        f"Percentage     : {att['attendance_percentage']:.2f}% "
        f"(Threshold: {att['threshold']:.2f}%)",
        f"Status         : {standing['attendance_status']}",
        "",
        f"ACADEMIC PERFORMANCE (SEMESTER {acad['semester']})",
        "-" * 64,
    ]

    if acad["subjects"]:
        lines.append(f"{'Subject':<32} {'Marks':>12} {'Percent':>9} {'Grade':>6}")
        lines.append("-" * 64)
        for subj in acad["subjects"]:
            marks_str = f"{subj['marks_obtained']:.1f}/{subj['max_marks']:.1f}"
            lines.append(
                f"{subj['subject']:<32} {marks_str:>12} "
                f"{subj['percentage']:>8.2f}% {subj['grade']:>6}"
            )
        lines.append("-" * 64)
        total_str = f"{acad['total_marks_obtained']:.1f}/{acad['total_max_marks']:.1f}"
        lines.append(
            f"{'TOTAL':<32} {total_str:>12} "
            f"{acad['percentage']:>8.2f}% {acad['grade']:>6}"
        )
    else:
        lines.append("No subject marks recorded for this semester.")

    lines.extend(
        [
            "",
            "OVERALL STANDING",
            "-" * 64,
            f"Academic Status: {standing['academic_status']}",
            f"Remarks        : {standing['overall_remarks']}",
            "=" * 64,
        ]
    )
    return "\n".join(lines)


def _rows_to_dataframe(
    rows: Sequence[Mapping[str, Any]],
    columns: Sequence[str] | None = None,
    *,
    require_columns_when_empty: bool = False,
    sanitize_formulas: bool = True,
) -> tuple[pd.DataFrame, list[str]]:
    if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)):
        raise ValidationError("'rows' must be a sequence of dictionaries.")

    if len(rows) == 0:
        if require_columns_when_empty and not columns:
            raise ValidationError("Provide 'columns' when exporting an empty row list.")
        col_list = list(columns) if columns is not None else []
        return pd.DataFrame(columns=col_list), col_list

    processed_rows = [
        {k: (_sanitize_csv_cell(v) if sanitize_formulas else v) for k, v in row.items()}
        for row in rows
    ]
    df = pd.DataFrame(processed_rows)
    col_list = list(columns) if columns is not None else list(df.columns)
    missing = [col for col in col_list if col not in df.columns]
    if missing:
        raise ValidationError(f"Requested export columns missing from rows: {missing}")
    return df[col_list], col_list


def report_rows_to_csv_string(
    rows: Sequence[Mapping[str, Any]],
    *,
    columns: Sequence[str] | None = None,
    sanitize_formulas: bool = True,
) -> str:
    """Convert tabular report rows into a CSV string (with formula neutralization enabled by default)."""
    df, _ = _rows_to_dataframe(rows, columns=columns, sanitize_formulas=sanitize_formulas)
    return df.to_csv(index=False)


def export_report_to_csv(
    rows: Sequence[Mapping[str, Any]],
    filepath: str | Path,
    *,
    columns: Sequence[str] | None = None,
    sanitize_formulas: bool = True,
) -> Path:
    """Atomically export tabular report rows to a CSV file on disk.

    Refuses to overwrite core EduTrack runtime or sample CSV files
    (``students.csv``, ``attendance.csv``, ``marks.csv``).
    """
    target_resolved = Path(filepath).resolve()
    protected_paths = {
        get_data_path(name).resolve()
        for name in (STUDENTS_FILENAME, ATTENDANCE_FILENAME, MARKS_FILENAME)
    } | {
        get_data_path(name, data_dir=BASE_DIR / "data").resolve()
        for name in (STUDENTS_FILENAME, ATTENDANCE_FILENAME, MARKS_FILENAME)
    } | {
        get_data_path(name, data_dir=SAMPLE_DATA_DIR).resolve()
        for name in (STUDENTS_FILENAME, ATTENDANCE_FILENAME, MARKS_FILENAME)
    }
    if target_resolved in protected_paths:
        raise ValidationError(
            f"Cannot export report over core EduTrack data file '{filepath}'.",
            field="filepath",
        )

    df, col_list = _rows_to_dataframe(
        rows,
        columns=columns,
        require_columns_when_empty=True,
        sanitize_formulas=sanitize_formulas,
    )
    return write_csv_safe(filepath, df, col_list)
