# EduTrack — Member 1 Final Backend Handover Document

**Project:** EduTrack — Student Academic Management System  
**Prepared by:** Member 1 (Backend Engineer)  
**Handover target:** Member 2 (Streamlit Frontend Engineer)  
**Handover Status:** **COMPLETED AND VERIFIED** *(all backend modules, docs, synthetic sample data in `sample_data/`, 54 Pytest test functions / 92 parametrized cases, and the 12-step `verify_backend.py` end-to-end check are complete and runtime-verified: `92 passed in 4.29s` on Python 3.14.7 with `pandas 3.0.5`, `numpy 2.5.2`, and `pytest 9.1.1`)*.

---

## 1. Handover Audit Checklist (10-Point Verification)

| # | Check | Verification Result | Notes / Evidence |
| :--- | :--- | :--- | :--- |
| 1 | Public functions in `BACKEND_INTEGRATION.md` inspected | **Verified** | All 42 functions documented across `backend/*` and `utils/*` inspected line-by-line. |
| 2 | Every documented function exists | **Verified** | 100% of documented functions exist in their target modules. |
| 3 | Function signatures match documentation | **Verified** | Parameters, keyword-only `*` markers, defaults, and type annotations match source code exactly. |
| 4 | Return values match documented structures | **Verified** | Predictable plain Python `dict`, `list[dict]`, `float`, `str`, `bool`, `Path`, `pd.DataFrame`. |
| 5 | Exceptions are consistent | **Verified** | All domain/storage/validation errors inherit from `EduTrackError` (`ValidationError`, `DuplicateRecordError`, `RecordNotFoundError`, `DataStorageError`). |
| 6 | CSV schemas match across all modules | **Verified** | Centralized in `backend/config.py` and consistent across `student.py`, `attendance.py`, `marks.py`, `analytics.py`, `reports.py`, and `sample_data/*.csv`. |
| 7 | Analytics work with empty datasets | **Verified (runtime)** | All 7 analytics functions return `0`/`0.0`/`[]`/`{}` cleanly when CSVs are empty (no division-by-zero or `NaN`), verified by `tests/test_marks.py`. |
| 8 | Reports handle missing attendance or marks | **Verified (runtime)** | `generate_student_academic_report()` and `format_student_report_text()` cleanly render `"No Records"` / `"No Marks Recorded"` / `"N/A"`, verified by `tests/test_marks.py` and `verify_backend.py`. |
| 9 | Test fixtures isolate application data | **Verified (runtime)** | `tests/conftest.py` auto-redirects `backend.config.DEFAULT_DATA_DIR` to `tmp_path` (`autouse=True`); bundled `sample_data/*.csv` and runtime `data/` remain untouched after full Pytest runs and `export_report_to_csv()` blocks overwriting both `data/*.csv` and `sample_data/*.csv`. |
| 10 | Member 2 can import without circular imports | **Verified (runtime)** | Strict 6-level DAG (`exceptions` → `config` → `validation`/`storage` → `student` → `attendance`/`marks` → `analytics`/`reports`); runtime import check passed with zero circular imports and no `streamlit` dependency. |

---

## 2. Public Backend Function Inventory & Exact Signatures

> Every CSV-backed function accepts optional `data_dir: str | Path | None = None` (defaults to `data/`).

### A. Student Management — `backend/student.py`

```python
add_student(
    student_data: Mapping[str, Any] | None = None,
    *,
    student_id: str | None = None,
    full_name: str | None = None,
    email: str | None = None,
    phone_number: str | None = None,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    admission_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

get_all_students(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    sort_by: str | None = "student_id",
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

get_student_by_id(
    student_id: str,
    *,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

search_students(
    query: str,
    *,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

update_student(
    student_id: str,
    updates: Mapping[str, Any],
    *,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

delete_student(
    student_id: str,
    *,
    cascade: bool = True,
    data_dir: str | Path | None = None,
) -> bool

student_exists(
    student_id: str,
    *,
    data_dir: str | Path | None = None,
) -> bool
```

### B. Attendance Management — `backend/attendance.py`

```python
record_attendance(
    student_id: str,
    attendance_date: str | date,
    status: str,
    *,
    remarks: str = "",
    data_dir: str | Path | None = None,
) -> dict[str, Any]

record_bulk_attendance(
    records: Sequence[Mapping[str, Any]],
    *,
    overwrite: bool = False,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

update_attendance(
    student_id: str,
    attendance_date: str | date,
    status: str,
    *,
    remarks: str | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

get_student_attendance(
    student_id: str,
    *,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

get_attendance_by_date(
    attendance_date: str | date,
    *,
    include_student_details: bool = True,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

calculate_attendance_percentage(
    student_id: str,
    *,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> float

get_attendance_shortage_students(
    threshold: float | None = None,
    *,
    include_zero_classes: bool = False,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

get_attendance_summary(
    student_id: str | None = None,
    *,
    threshold: float | None = None,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

get_subject_attendance_summary(
    *,
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]
```

### C. Marks Management — `backend/marks.py`

```python
add_marks(
    student_id: str,
    subject: str,
    marks_obtained: float,
    *,
    semester: int | None = None,
    max_marks: float | None = None,
    subject_max_marks: Mapping[str, float] | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float = PASS_PERCENTAGE,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

update_marks(
    student_id: str,
    subject: str,
    marks_obtained: float,
    *,
    semester: int | None = None,
    max_marks: float | None = None,
    subject_max_marks: Mapping[str, float] | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float = PASS_PERCENTAGE,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

get_student_marks(
    student_id: str,
    *,
    semester: int | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float = PASS_PERCENTAGE,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

calculate_total_marks(
    student_id: str,
    *,
    semester: int | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

calculate_percentage(marks_obtained: float, max_marks: float) -> float

calculate_student_percentage(
    student_id: str,
    *,
    semester: int | None = None,
    data_dir: str | Path | None = None,
) -> float

calculate_grade(
    percentage: float,
    *,
    grading_scale: GradingScale | None = None,
) -> str

get_semester_result_summary(
    student_id: str,
    *,
    semester: int | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

get_all_semester_results(
    *,
    semester: int | None = None,
    course: str | None = None,
    section: str | None = None,
    grading_scale: GradingScale | None = None,
    pass_percentage: float | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

load_marks_dataframe(data_dir: str | Path | None = None) -> pd.DataFrame
```

### D. Analytics — `backend/analytics.py`

```python
get_dashboard_statistics(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    attendance_threshold: float | None = None,
    grading_scale: GradingScale | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

get_class_overview(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    attendance_threshold: float | None = None,
    grading_scale: GradingScale | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]

get_subject_statistics(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    pass_percentage: float | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

get_subject_performance_summary(
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    pass_percentage: float | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

get_top_performers(
    limit: int = 5,
    *,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    grading_scale: GradingScale | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

get_at_risk_students(
    *,
    attendance_threshold: float | None = None,
    marks_threshold: float | None = None,
    course: str | None = None,
    semester: int | None = None,
    section: str | None = None,
    data_dir: str | Path | None = None,
) -> list[dict[str, Any]]

get_course_distribution(*, data_dir: str | Path | None = None) -> list[dict[str, Any]]
```

### E. Reports, Storage, Config & Validation — `utils/reports.py`, `utils/storage.py`, `backend/config.py`, `backend/validation.py`

```python
# utils/reports.py
generate_student_academic_report(
    student_id: str,
    *,
    semester: int | None = None,
    attendance_threshold: float | None = None,
    grading_scale: GradingScale | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]
format_student_report_text(report: Mapping[str, Any]) -> str
report_rows_to_csv_string(
    rows: Sequence[Mapping[str, Any]],
    *,
    columns: Sequence[str] | None = None,
    sanitize_formulas: bool = True,
) -> str
export_report_to_csv(
    rows: Sequence[Mapping[str, Any]],
    filepath: str | Path,
    *,
    columns: Sequence[str] | None = None,
    sanitize_formulas: bool = True,
) -> Path

# utils/storage.py
ensure_csv_exists(filepath: str | Path, columns: Sequence[str]) -> Path
read_csv_safe(
    filepath: str | Path,
    columns: Sequence[str],
    dtypes: Mapping[str, Any] | None = None,
    *,
    auto_create: bool = True,
    recover_corrupted: bool = False,
) -> pd.DataFrame
write_csv_safe(filepath: str | Path, df: pd.DataFrame, columns: Sequence[str]) -> Path
update_csv_safely(
    filepath: str | Path,
    columns: Sequence[str],
    updater: Callable[[pd.DataFrame], pd.DataFrame],
    dtypes: Mapping[str, Any] | None = None,
) -> pd.DataFrame
backup_csv(filepath: str | Path, backup_dir: str | Path | None = None, suffix: str = "bak") -> Path
restore_csv(
    backup_path: str | Path,
    target_path: str | Path,
    columns: Sequence[str],
    dtypes: Mapping[str, Any] | None = None,
) -> pd.DataFrame
recover_corrupted_csv(
    filepath: str | Path,
    columns: Sequence[str],
    dtypes: Mapping[str, Any] | None = None,
) -> tuple[pd.DataFrame, Path | None]
append_rows(
    df: pd.DataFrame,
    rows: Sequence[Mapping[str, Any]],
    columns: Sequence[str],
    dtypes: Mapping[str, Any] | None = None,
) -> pd.DataFrame
initialize_data_files(data_dir: str | Path | None = None) -> dict[str, Path]
load_sample_data(
    data_dir: str | Path | None = None,
    *,
    sample_dir: str | Path | None = None,
    overwrite: bool = False,
) -> dict[str, Path]

# backend/config.py
get_data_path(filename: str, data_dir: str | Path | None = None) -> Path
find_configured_subject_max_marks(subject: str, subject_max_marks: Mapping[str, float] | None = None) -> float | None
get_subject_max_marks(subject: str, subject_max_marks: Mapping[str, float] | None = None) -> float
get_logger(name: str | None = None) -> logging.Logger
configure_logging(level: int = logging.INFO, log_file: str | Path | None = None) -> logging.Logger

# backend/validation.py
validate_student_id(student_id: Any) -> str
validate_full_name(full_name: Any) -> str
validate_email(email: Any) -> str
validate_phone_number(phone_number: Any) -> str
validate_course(course: Any) -> str
validate_semester(semester: Any) -> int
validate_section(section: Any) -> str
validate_date(date_value: Any, *, field: str = "date") -> str
validate_attendance_status(status: Any) -> str
validate_remarks(remarks: Any) -> str
validate_subject(subject: Any) -> str
validate_marks(marks_obtained: Any, max_marks: Any) -> tuple[float, float]
validate_percentage(percentage: Any, *, field: str = "percentage") -> float
validate_threshold(threshold: Any) -> float
validate_student_payload(student_data: Mapping[str, Any], *, partial: bool = False) -> dict[str, Any]
```

---

## 3. CSV Schemas

All schemas are centralized in `backend/config.py`. Bundled synthetic fixtures live in `sample_data/` (tracked in Git) while runtime CSV files live in `data/` (ignored by `.gitignore`, initialized via `initialize_data_files()` or seeded safely with `load_sample_data()`):

| CSV File | Columns (Exact Order) | Pandas Dtypes | Keys & Constraints |
| :--- | :--- | :--- | :--- |
| `data/students.csv` | `student_id`, `full_name`, `email`, `phone_number`, `course`, `semester`, `section`, `admission_date` | `string`, `string`, `string`, `string`, `string`, `Int64`, `string`, `string` | Unique `student_id` (case-insensitive); unique lowercase `email`; `semester` in `1..12`; ISO `YYYY-MM-DD` `admission_date`. |
| `data/attendance.csv` | `student_id`, `date`, `status`, `remarks` | `string`, `string`, `string`, `string` | `student_id` must exist in `students.csv`; unique `(student_id, date)`; `status` in `{"Present", "Absent"}`; `remarks` optional (`""` when empty, max 250 chars, no leading `=`/`@`). |
| `data/marks.csv` | `student_id`, `semester`, `subject`, `marks_obtained`, `max_marks` | `string`, `Int64`, `string`, `float64`, `float64` | `student_id` must exist in `students.csv`; unique `(student_id, semester, subject)`; `0 <= marks_obtained <= max_marks`; `max_marks > 0` validated against `SUBJECT_MAX_MARKS` (default `100.0`, labs `50.0`). |

---

## 4. Expected Input & Output Examples

### Student Registration
```python
from backend.student import add_student

# Input
res = add_student(
    student_id="STU2026010",
    full_name="Riya Sen",
    email="Riya.Sen@Example.EDU",
    phone_number="+91-9800000110",
    course="BCA",
    semester=3,
    section="a",
    admission_date="2025-08-01",
)
# Output
# {
#     "student_id": "STU2026010",
#     "full_name": "Riya Sen",
#     "email": "riya.sen@example.edu",
#     "phone_number": "+91-9800000110",
#     "course": "BCA",
#     "semester": 3,
#     "section": "A",
#     "admission_date": "2025-08-01",
# }
```

### Attendance Summary & Shortage
```python
from backend.attendance import get_attendance_summary, get_attendance_shortage_students

# Single student summary (e.g., STU2026003 in sample data: 3/6 Present)
# {
#     "student_id": "STU2026003", "full_name": "Rohan Verma",
#     "course": "B.Tech Computer Science", "semester": 3, "section": "B",
#     "total_classes": 6, "present_classes": 3, "absent_classes": 3,
#     "attendance_percentage": 50.0, "threshold": 75.0, "below_threshold": True
# }

# Zero-class student (STU2026006 in sample data)
# total_classes=0, present_classes=0, absent_classes=0,
# attendance_percentage=0.0, below_threshold=False
```

### Semester Result Summary & Dashboard Statistics
```python
from backend.marks import get_semester_result_summary
from backend.analytics import get_dashboard_statistics

# get_semester_result_summary("STU2026001") ->
# {
#     "student_id": "STU2026001", "full_name": "Aarav Sharma",
#     "course": "B.Tech Computer Science", "semester": 3, "section": "A",
#     "subject_count": 4, "subjects": [...],
#     "total_marks_obtained": 323.0, "total_max_marks": 350.0,
#     "percentage": 92.29, "grade": "A+", "pass_percentage": 40.0,
#     "passed_subjects": [...], "failed_subjects": [],
#     "result_status": "Pass",
#     "highest_subject": {"subject": "Python Lab", "marks_obtained": 48.0, "max_marks": 50.0, "percentage": 96.0},
#     "lowest_subject": {"subject": "Data Structures", "marks_obtained": 89.0, "max_marks": 100.0, "percentage": 89.0},
# }

# get_dashboard_statistics() ->
# {
#     "total_students": 6, "courses_count": 3, "courses": [...],
#     "attendance_threshold": 75.0, "students_with_attendance": 5,
#     "average_attendance_percentage": 76.67, "attendance_shortage_count": 2,
#     "students_with_marks": 5, "average_marks_percentage": ...,
#     "median_marks_percentage": ..., "highest_marks_percentage": ...,
#     "lowest_marks_percentage": ..., "std_marks_percentage": ...,
#     "pass_count": 4, "fail_count": 1, "no_marks_count": 1,
#     "pass_rate": 80.0, "grade_distribution": {...},
# }
```

---

## 5. Exception Handling Conventions

All backend errors inherit from `backend.exceptions.EduTrackError`:

- `ValidationError(message, field=...)` — Invalid format, missing required field, invalid date/marks/semester, formula-prefixed remarks, path traversal, or attempt to export over core CSVs.
- `DuplicateRecordError(message)` — Duplicate `student_id`, duplicate `email`, duplicate `(student_id, date)` attendance, or duplicate `(student_id, semester, subject)` marks.
- `RecordNotFoundError(message)` — Unknown `student_id` or missing attendance/marks record on update.
- `DataStorageError(message)` — Missing CSV (`auto_create=False`), corrupted/unreadable CSV, missing columns, invalid persisted types/score ranges, or I/O write failure.

Catch specific subclasses first, falling back to `EduTrackError` for general UI banners.

---

## 6. Dependency Installation Instructions

```cmd
cd /d d:\Edutrack
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` installs only backend/testing dependencies (`pandas>=2.0.0`, `numpy>=1.24.0`, `pytest>=8.0.0`). For Member 2's Streamlit UI (`app.py`), also install:

```cmd
pip install streamlit
```

---

## 7. Test Execution Instructions & Verified Results

```cmd
cd /d d:\Edutrack
.venv\Scripts\activate
python -m pytest -v
python verify_backend.py
```

*(On Windows setups where `python` resolves to a Store alias blocked from loading native wheels, use `py -m pytest -v` and `py verify_backend.py`.)*

- **Test suite size:** 54 test functions (92 parametrized cases) across `tests/test_validation.py`, `tests/test_storage.py`, `tests/test_student.py`, `tests/test_attendance.py`, `tests/test_marks.py`, and `tests/test_integration.py`.
- **Data safety:** `tests/conftest.py` redirects `DEFAULT_DATA_DIR` to pytest `tmp_path` automatically so `data/` and `sample_data/*.csv` are never modified during testing.
- **Verified runtime results (Python 3.14.7, `pandas 3.0.5`, `numpy 2.5.2`, `pytest 9.1.1`):**
  - `py -m pytest --collect-only -q`: **92 tests collected** (exit code `0`)
  - `py -m pytest -v --tb=short`: **92 passed, 0 failed, 0 skipped** in `4.29s` (exit code `0`)
  - `py verify_backend.py`: **ALL BACKEND IMPORTS SUCCESSFUL (streamlit not imported; sample_data verified)** and **ALL 12 END-TO-END FUNCTIONAL WORKFLOW STEPS PASSED & CLEANED UP** (exit code `0`)

---

## 8. Integration Examples for Streamlit (`app.py`)

```python
import streamlit as st
from backend.analytics import get_dashboard_statistics, get_subject_statistics, get_top_performers
from backend.attendance import get_attendance_shortage_students, record_bulk_attendance
from backend.config import DEFAULT_ATTENDANCE_THRESHOLD, SUBJECT_MAX_MARKS, configure_logging
from backend.exceptions import DuplicateRecordError, EduTrackError, ValidationError
from backend.marks import add_marks, get_semester_result_summary
from backend.student import add_student, get_all_students, search_students
from utils.reports import (
    format_student_report_text,
    generate_student_academic_report,
    report_rows_to_csv_string,
)

configure_logging()

# Dashboard KPIs
stats = get_dashboard_statistics()
col1, col2, col3, col4 = st.columns(4)
col1.metric("Students", stats["total_students"])
col2.metric("Avg Attendance", f"{stats['average_attendance_percentage']}%")
col3.metric("Avg Marks", f"{stats['average_marks_percentage']}%")
col4.metric("Pass Rate", f"{stats['pass_rate']}%")

# Search & display students
query = st.text_input("Search by ID or Name")
rows = search_students(query) if query.strip() else get_all_students()
st.dataframe(rows, use_container_width=True)

# Safe form submission
with st.form("add_marks_form"):
    sid = st.selectbox("Student", [s["student_id"] for s in get_all_students()])
    subject = st.selectbox("Subject", list(SUBJECT_MAX_MARKS.keys()))
    marks = st.number_input("Marks", min_value=0.0, max_value=float(SUBJECT_MAX_MARKS[subject]), step=0.5)
    if st.form_submit_button("Save Marks"):
        try:
            saved = add_marks(sid, subject, marks)
            st.success(f"Saved {saved['subject']}: {saved['marks_obtained']}/{saved['max_marks']} ({saved['grade']})")
        except ValidationError as err:
            st.error(f"Invalid {err.field or 'input'}: {err.message}")
        except DuplicateRecordError as err:
            st.warning(err.message)
        except EduTrackError as err:
            st.error(err.message)

# Formula-safe CSV export & text report download
shortages = get_attendance_shortage_students(threshold=DEFAULT_ATTENDANCE_THRESHOLD)
st.download_button(
    "Download Shortage CSV",
    data=report_rows_to_csv_string(shortages),
    file_name="attendance_shortage.csv",
    mime="text/csv",
)
```

---

## 9. Known Limitations

1. **Single-process CSV concurrency:** Atomic writes (`os.replace`) protect against partial writes, but CSV persistence does not provide distributed multi-server locking for high-concurrency multi-process writes.
2. **Daily attendance key granularity:** `attendance.csv` enforces one record per `(student_id, date)`; optional subject/session tags are stored in `remarks` and aggregated via `get_subject_attendance_summary()`.
3. **Direct low-level helper input validation:** Calling `backend.config.get_subject_max_marks(None)` directly (bypassing `add_marks`/`update_marks`) expects a string `subject`, and `format_student_report_text()` expects a report dict shaped like `generate_student_academic_report()`'s output.
4. **Frontend integration completed:** Member 2's Streamlit frontend (`app.py`, `frontend/`, `tests/test_frontend.py`) is now implemented and integrated with this backend; see `FRONTEND_INTEGRATION.md` and `USER_GUIDE.md`.
