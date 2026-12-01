# EduTrack — Backend Integration Guide for Member 2 (Streamlit Frontend)

This document defines the exact Python API contract between **Member 1's backend** (`backend/`, `utils/`) and **Member 2's Streamlit frontend** (`app.py`).

All backend functions are completely independent of Streamlit, return standard Python data structures (`dict`, `list[dict]`, `float`, `str`, `bool`), and raise specific subclasses of `EduTrackError` for predictable UI error handling.

---

## 1. Quick Import Pattern for `app.py`

Import functions directly from their domain modules (not from `backend` root):

```python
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
    DEFAULT_ATTENDANCE_THRESHOLD,
    DEFAULT_GRADING_SCALE,
    SAMPLE_DATA_DIR,
    SUBJECT_MAX_MARKS,
    configure_logging,
    get_subject_max_marks,
)
from backend.exceptions import (
    DataStorageError,
    DuplicateRecordError,
    EduTrackError,
    RecordNotFoundError,
    ValidationError,
)
from backend.marks import (
    add_marks,
    calculate_grade,
    calculate_percentage,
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
    student_exists,
    update_student,
)
from utils.reports import (
    export_report_to_csv,
    format_student_report_text,
    generate_student_academic_report,
    report_rows_to_csv_string,
)
```

---

## 2. Exception Handling Contract

Always catch `EduTrackError` subclasses in Streamlit form handlers:

| Exception | Meaning | Suggested Streamlit UI Feedback |
| :--- | :--- | :--- |
| `ValidationError` | Invalid field format, missing required field, out-of-range marks/semester/date, or unsafe export target. Check `err.field` for the field name. | `st.error(f"Invalid {err.field}: {err.message}")` |
| `DuplicateRecordError` | Duplicate `student_id`, `email`, `(student_id, date)` attendance, or `(student_id, semester, subject)` marks. | `st.warning(err.message)` |
| `RecordNotFoundError` | Student ID or target attendance/marks record does not exist. | `st.warning(err.message)` |
| `DataStorageError` | Corrupted CSV, missing schema columns, or filesystem I/O error. | `st.error(err.message)` |

---

## 3. Complete Public Function Reference

> Every CSV-backed function also accepts an optional keyword-only `data_dir: str | Path | None = None` parameter (defaulting to `data/`) and may raise `DataStorageError`.

### A. Student Management (`backend/student.py`)

#### `add_student`
- **Parameters:** `student_data: Mapping[str, Any] | None = None`, `*, student_id: str | None = None`, `full_name: str | None = None`, `email: str | None = None`, `phone_number: str | None = None`, `course: str | None = None`, `semester: int | None = None`, `section: str | None = None`, `admission_date: str | date | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `DuplicateRecordError`, `DataStorageError`
- **Example:**
  ```python
  student = add_student(
      student_id="STU2026010",
      full_name="Riya Sen",
      email="riya.sen@example.edu",
      phone_number="+91-9800000110",
      course="BCA",
      semester=3,
      section="A",
      admission_date="2025-08-01",
  )
  ```

#### `get_all_students`
- **Parameters:** `*, course: str | None = None`, `semester: int | None = None`, `section: str | None = None`, `sort_by: str | None = "student_id"`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  students = get_all_students(course="BCA", semester=3)
  ```

#### `get_student_by_id`
- **Parameters:** `student_id: str`, `*, data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  profile = get_student_by_id("STU2026001")
  ```

#### `search_students`
- **Parameters:** `query: str`, `*, data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]` (returns `[]` on blank whitespace)
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  matches = search_students("aarav")
  ```

#### `update_student`
- **Parameters:** `student_id: str`, `updates: Mapping[str, Any]`, `*, data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DuplicateRecordError`, `DataStorageError`
- **Example:**
  ```python
  updated = update_student("STU2026001", {"semester": 4, "section": "B"})
  ```

#### `delete_student`
- **Parameters:** `student_id: str`, `*, cascade: bool = True`, `data_dir: str | Path | None = None`
- **Return type:** `bool`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  delete_student("STU2026001", cascade=True)
  ```

#### `student_exists`
- **Parameters:** `student_id: str`, `*, data_dir: str | Path | None = None`
- **Return type:** `bool`
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  exists = student_exists("STU2026001")
  ```

---

### B. Attendance Management (`backend/attendance.py`)

#### `record_attendance`
- **Parameters:** `student_id: str`, `attendance_date: str | date`, `status: str`, `*, remarks: str = ""`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DuplicateRecordError`, `DataStorageError`
- **Example:**
  ```python
  entry = record_attendance("STU2026001", "2026-10-15", "Present")
  ```

#### `record_bulk_attendance`
- **Parameters:** `records: Sequence[Mapping[str, Any]]`, `*, overwrite: bool = False`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DuplicateRecordError`, `DataStorageError`
- **Example:**
  ```python
  saved = record_bulk_attendance(
      [
          {"student_id": "STU2026001", "date": "2026-10-15", "status": "Present"},
          {"student_id": "STU2026002", "date": "2026-10-15", "status": "Absent", "remarks": "Leave"},
      ],
      overwrite=True,
  )
  ```

#### `update_attendance`
- **Parameters:** `student_id: str`, `attendance_date: str | date`, `status: str`, `*, remarks: str | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  updated = update_attendance("STU2026002", "2026-10-15", "Present", remarks="Arrived late")
  ```

#### `get_student_attendance`
- **Parameters:** `student_id: str`, `*, start_date: str | date | None = None`, `end_date: str | date | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  history = get_student_attendance("STU2026001", start_date="2026-10-01", end_date="2026-10-31")
  ```

#### `get_attendance_by_date`
- **Parameters:** `attendance_date: str | date`, `*, include_student_details: bool = True`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  daily_rows = get_attendance_by_date("2026-10-05")
  ```

#### `calculate_attendance_percentage`
- **Parameters:** `student_id: str`, `*, start_date: str | date | None = None`, `end_date: str | date | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `float` (`0.0` when total classes == `0`)
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  pct = calculate_attendance_percentage("STU2026001")
  ```

#### `get_attendance_shortage_students`
- **Parameters:** `threshold: float | None = None`, `*, include_zero_classes: bool = False`, `course: str | None = None`, `semester: int | None = None`, `section: str | None = None`, `start_date: str | date | None = None`, `end_date: str | date | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  shortages = get_attendance_shortage_students(threshold=75.0)
  ```

#### `get_attendance_summary`
- **Parameters:** `student_id: str | None = None`, `*, threshold: float | None = None`, `start_date: str | date | None = None`, `end_date: str | date | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  overall = get_attendance_summary(threshold=75.0)
  student_att = get_attendance_summary("STU2026001", threshold=75.0)
  ```

#### `get_subject_attendance_summary`
- **Parameters:** `*, start_date: str | date | None = None`, `end_date: str | date | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]` (grouped by leading `[Subject]` tag in `remarks`, defaulting untagged entries to `"General / Daily"`)
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  subject_att = get_subject_attendance_summary()
  ```

---

### C. Marks Management (`backend/marks.py`)

#### `add_marks`
- **Parameters:** `student_id: str`, `subject: str`, `marks_obtained: float`, `*, semester: int | None = None`, `max_marks: float | None = None`, `subject_max_marks: Mapping[str, float] | None = None`, `grading_scale: Sequence[tuple[float, str]] | None = None`, `pass_percentage: float = 40.0`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DuplicateRecordError`, `DataStorageError`
- **Example:**
  ```python
  record = add_marks("STU2026006", "Python Lab", 44.0)
  ```

#### `update_marks`
- **Parameters:** `student_id: str`, `subject: str`, `marks_obtained: float`, `*, semester: int | None = None`, `max_marks: float | None = None`, `subject_max_marks: Mapping[str, float] | None = None`, `grading_scale: Sequence[tuple[float, str]] | None = None`, `pass_percentage: float = 40.0`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  updated = update_marks("STU2026006", "Python Lab", 47.0)
  ```

#### `get_student_marks`
- **Parameters:** `student_id: str`, `*, semester: int | None = None`, `grading_scale: Sequence[tuple[float, str]] | None = None`, `pass_percentage: float = 40.0`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  marks = get_student_marks("STU2026001", semester=3)
  ```

#### `calculate_total_marks`
- **Parameters:** `student_id: str`, `*, semester: int | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  totals = calculate_total_marks("STU2026001", semester=3)
  ```

#### `calculate_percentage`
- **Parameters:** `marks_obtained: float`, `max_marks: float`
- **Return type:** `float` (`0.0` for `0/0`)
- **Exceptions:** `ValidationError`
- **Example:**
  ```python
  pct = calculate_percentage(45.0, 50.0)  # 90.0
  ```

#### `calculate_student_percentage`
- **Parameters:** `student_id: str`, `*, semester: int | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `float` (`0.0` if no marks exist)
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  overall_pct = calculate_student_percentage("STU2026001", semester=3)
  ```

#### `calculate_grade`
- **Parameters:** `percentage: float`, `*, grading_scale: Sequence[tuple[float, str]] | None = None`
- **Return type:** `str`
- **Exceptions:** `ValidationError`
- **Example:**
  ```python
  grade = calculate_grade(86.5)  # "A"
  ```

#### `get_semester_result_summary`
- **Parameters:** `student_id: str`, `*, semester: int | None = None`, `grading_scale: Sequence[tuple[float, str]] | None = None`, `pass_percentage: float | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]`
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  result = get_semester_result_summary("STU2026001")
  ```

#### `get_all_semester_results`
- **Parameters:** `*, semester: int | None = None`, `course: str | None = None`, `section: str | None = None`, `grading_scale: Sequence[tuple[float, str]] | None = None`, `pass_percentage: float | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  results = get_all_semester_results(course="B.Tech Computer Science", semester=3)
  ```

---

### D. Analytics (`backend/analytics.py`)

#### `get_dashboard_statistics` / `get_class_overview`
- **Parameters:** `*, course: str | None = None`, `semester: int | None = None`, `section: str | None = None`, `attendance_threshold: float | None = None`, `grading_scale: Sequence[tuple[float, str]] | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]` containing `total_students`, `courses_count`, `courses`, `attendance_threshold`, `students_with_attendance`, `average_attendance_percentage`, `attendance_shortage_count`, `students_with_marks`, `average_marks_percentage`, `median_marks_percentage`, `highest_marks_percentage`, `lowest_marks_percentage`, `std_marks_percentage`, `pass_count`, `fail_count`, `no_marks_count`, `pass_rate`, `grade_distribution`.
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  stats = get_dashboard_statistics()
  ```

#### `get_subject_statistics` / `get_subject_performance_summary`
- **Parameters:** `*, course: str | None = None`, `semester: int | None = None`, `section: str | None = None`, `pass_percentage: float | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]` (each entry includes `subject`, `student_count`, `average_marks`, `highest_marks`, `lowest_marks`, `max_marks`, `average_percentage`, `median_percentage`, `highest_percentage`, `lowest_percentage`, `std_percentage`, `pass_count`, `pass_rate`).
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  subjects = get_subject_statistics(semester=3)
  ```

#### `get_top_performers`
- **Parameters:** `limit: int = 5`, `*, course: str | None = None`, `semester: int | None = None`, `section: str | None = None`, `grading_scale: Sequence[tuple[float, str]] | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  top3 = get_top_performers(limit=3)
  ```

#### `get_at_risk_students`
- **Parameters:** `*, attendance_threshold: float | None = None`, `marks_threshold: float | None = None`, `course: str | None = None`, `semester: int | None = None`, `section: str | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  flagged = get_at_risk_students(attendance_threshold=75.0, marks_threshold=40.0)
  ```

#### `get_course_distribution`
- **Parameters:** `*, data_dir: str | Path | None = None`
- **Return type:** `list[dict[str, Any]]`
- **Exceptions:** `DataStorageError`
- **Example:**
  ```python
  dist = get_course_distribution()
  ```

---

### E. Reporting & Storage Utilities (`utils/reports.py`, `utils/storage.py`)

#### `generate_student_academic_report`
- **Parameters:** `student_id: str`, `*, semester: int | None = None`, `attendance_threshold: float | None = None`, `grading_scale: Sequence[tuple[float, str]] | None = None`, `data_dir: str | Path | None = None`
- **Return type:** `dict[str, Any]` (`generated_at`, `student`, `attendance`, `academics`, `standing`)
- **Exceptions:** `ValidationError`, `RecordNotFoundError`, `DataStorageError`
- **Example:**
  ```python
  report = generate_student_academic_report("STU2026001")
  ```

#### `format_student_report_text`
- **Parameters:** `report: Mapping[str, Any]`
- **Return type:** `str`
- **Exceptions:** `ValidationError`
- **Example:**
  ```python
  txt = format_student_report_text(report)
  ```

#### `report_rows_to_csv_string`
- **Parameters:** `rows: Sequence[Mapping[str, Any]]`, `*, columns: Sequence[str] | None = None`, `sanitize_formulas: bool = True`
- **Return type:** `str`
- **Exceptions:** `ValidationError`
- **Example:**
  ```python
  csv_bytes = report_rows_to_csv_string(get_attendance_shortage_students())
  ```

#### `export_report_to_csv`
- **Parameters:** `rows: Sequence[Mapping[str, Any]]`, `filepath: str | Path`, `*, columns: Sequence[str] | None = None`, `sanitize_formulas: bool = True`
- **Return type:** `Path`
- **Exceptions:** `ValidationError`, `DataStorageError`
- **Example:**
  ```python
  export_report_to_csv(get_top_performers(), "exports/top_performers.csv")
  ```

#### Storage Helpers (`utils/storage.py`)
- `ensure_csv_exists(filepath, columns) -> Path`
- `read_csv_safe(filepath, columns, dtypes=None, *, auto_create=True, recover_corrupted=False) -> pd.DataFrame`
- `write_csv_safe(filepath, df, columns) -> Path`
- `update_csv_safely(filepath, columns, updater, dtypes=None) -> pd.DataFrame`
- `backup_csv(filepath, backup_dir=None, suffix="bak") -> Path`
- `restore_csv(backup_path, target_path, columns, dtypes=None) -> pd.DataFrame`
- `recover_corrupted_csv(filepath, columns, dtypes=None) -> tuple[pd.DataFrame, Path | None]`
- `initialize_data_files(data_dir=None) -> dict[str, Path]`
- `load_sample_data(data_dir=None, *, sample_dir=None, overwrite=False) -> dict[str, Path]`

---

## 4. Streamlit Integration Cookbook

```python
import streamlit as st
from backend.analytics import get_dashboard_statistics, get_subject_statistics, get_top_performers
from backend.attendance import get_attendance_shortage_students, record_bulk_attendance
from backend.config import DEFAULT_ATTENDANCE_THRESHOLD, SUBJECT_MAX_MARKS, configure_logging
from backend.exceptions import DuplicateRecordError, EduTrackError, RecordNotFoundError, ValidationError
from backend.marks import add_marks, get_semester_result_summary
from backend.student import add_student, get_all_students, search_students
from utils.reports import (
    format_student_report_text,
    generate_student_academic_report,
    report_rows_to_csv_string,
)

configure_logging()

# 1. Dashboard KPI Cards
stats = get_dashboard_statistics()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Students", stats["total_students"])
c2.metric("Avg Attendance", f"{stats['average_attendance_percentage']}%")
c3.metric("Avg Marks", f"{stats['average_marks_percentage']}%")
c4.metric("Pass Rate", f"{stats['pass_rate']}%")

# 2. Daily Roll-Call Attendance Sheet
students = get_all_students()
attendance_date = st.date_input("Attendance Date")
roll_call = [
    {"student_id": s["student_id"], "date": attendance_date, "status": "Present"}
    for s in students
]
if st.button("Save Daily Attendance"):
    try:
        record_bulk_attendance(roll_call, overwrite=True)
        st.success("Daily attendance saved.")
    except EduTrackError as err:
        st.error(err.message)

# 3. Subject Marks Entry (auto-fill max marks from backend config)
subject = st.selectbox("Subject", list(SUBJECT_MAX_MARKS.keys()))
max_allowed = SUBJECT_MAX_MARKS[subject]
score = st.number_input("Marks Obtained", min_value=0.0, max_value=float(max_allowed), step=0.5)

# 4. Downloadable Reports (formula-safe CSV + plain-text report card)
shortages = get_attendance_shortage_students(threshold=DEFAULT_ATTENDANCE_THRESHOLD)
st.download_button(
    "Export Attendance Shortage CSV",
    data=report_rows_to_csv_string(shortages),
    file_name="attendance_shortage.csv",
    mime="text/csv",
)

if students:
    report = generate_student_academic_report(students[0]["student_id"])
    st.download_button(
        "Download Student Report Card",
        data=format_student_report_text(report),
        file_name=f"{students[0]['student_id']}_report.txt",
        mime="text/plain",
    )
```

---

## 5. Collaboration Rules

1. Never read or write `data/*.csv` or `sample_data/*.csv` directly from `app.py` — always go through backend functions so validation, uniqueness, and atomic writes remain consistent.
2. Runtime records live in `data/` (ignored by Git via `.gitignore`). Bundled synthetic fixtures live in `sample_data/`. Call `utils.storage.load_sample_data()` on an empty runtime folder if you want to provide a "Load Demo Data" action in Streamlit without ever overwriting existing user records.
3. `st.date_input()` returns a Python `datetime.date`, which `add_student`, `record_attendance`, `update_attendance`, and date-range filters accept natively.
4. Coordinate with Member 1 before changing CSV schemas, public function names, or grading/threshold defaults in `backend/config.py`.
