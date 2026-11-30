# EduTrack — Student Academic Management System (Backend)

EduTrack is a Python backend for managing student profiles, daily attendance, subject-wise marks, grading, descriptive summaries, and student academic reports using **Python 3, Pandas, NumPy, Regular Expressions (`re`), CSV storage, and Pytest**.

It is designed for direct Python import by Member 2's **Streamlit** frontend (`app.py`), which is managed separately and not included in this backend deliverable.

---

## 1. Project Structure

```text
EduTrack/
├── app.py                     # Managed by Member 2 (Streamlit frontend — not yet present)
├── backend/
│   ├── __init__.py            # Package marker
│   ├── config.py              # File paths, CSV schemas, academic rules, and logging setup
│   ├── exceptions.py          # Custom EduTrackError exception classes
│   ├── validation.py          # Regex and domain input validators
│   ├── student.py             # Module A: Student registration, lookup, search, update, delete
│   ├── attendance.py          # Module B: Daily attendance, %, shortage detection, summaries
│   ├── marks.py               # Module C: Subject marks, totals, %, grades, semester summaries
│   └── analytics.py           # Cohort and subject-level summaries (Pandas + NumPy)
├── utils/
│   ├── __init__.py            # Package marker
│   ├── storage.py             # Module D: Safe CSV reading, atomic writing, corruption recovery
│   └── reports.py             # Individual academic report generation and text/CSV export
├── sample_data/
│   ├── students.csv           # Synthetic sample student records (tracked in Git)
│   ├── attendance.csv         # Synthetic sample attendance records (tracked in Git)
│   └── marks.csv              # Synthetic sample marks records (tracked in Git)
├── data/
│   └── .gitkeep               # Runtime CSV storage directory (runtime data/*.csv ignored by Git)
├── tests/
│   ├── conftest.py            # Isolated temporary directory fixtures (never modifies data/)
│   ├── test_validation.py
│   ├── test_storage.py
│   ├── test_student.py
│   ├── test_attendance.py
│   ├── test_marks.py
│   └── test_integration.py
├── requirements.txt
├── .gitignore
├── verify_backend.py          # Standalone 12-step backend & import verification script
├── README.md
├── BACKEND_INTEGRATION.md     # Complete API & Streamlit integration guide for Member 2
└── HANDOVER.md                # Final Member 1 handover document and verified test results
```

---

## 2. Setup & Running Tests

### Prerequisites

- Python 3.10+

### Install Backend & Test Dependencies

```bash
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Windows (CMD):
.venv\Scripts\activate.bat
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

> When Member 2 integrates `app.py`, install `streamlit` in the same virtual environment (or add it to `requirements.txt` during integration).

### Run the Pytest Suite & Verification Script

All tests redirect CSV storage to temporary directories via pytest's `tmp_path` fixture and never modify `sample_data/` or runtime `data/`.

```bash
python -m pytest -v
python verify_backend.py
```

*(On Windows, if `python` points to an App Execution Alias restricted from loading compiled wheels, run `py -m pytest -v` and `py verify_backend.py`.)*

### Sample Data vs. Runtime Data

EduTrack keeps demonstration fixtures and live application records strictly separated:

- **Synthetic Sample Data (`sample_data/`):** Contains synthetic `@example.edu` demonstration files (`students.csv`, `attendance.csv`, `marks.csv`) committed to Git for demos, evaluation, and smoke tests. It contains no real student information.
- **Runtime Application Data (`data/`):** Stores live CSV files created when running the application. `data/*.csv` is excluded by `.gitignore` (while `data/.gitkeep` preserves the empty directory) so real or local student records are never accidentally committed to GitHub.
- **Initializing Runtime Storage or Loading Sample Data:**
  - All backend read/write functions auto-create missing runtime CSVs in `data/` with valid headers on first use (or call `utils.storage.initialize_data_files()` upfront).
  - To seed an empty runtime `data/` directory with the bundled synthetic dataset for local demos, call:
    ```python
    from utils.storage import load_sample_data

    load_sample_data()  # Copies sample_data/*.csv -> data/*.csv only when data/ has no existing records
    ```
  - By default (`overwrite=False`), `load_sample_data()` **never overwrites existing user data**. Pass `overwrite=True` only when you explicitly want to reset `data/` back to the synthetic demo dataset.
  - For read-only inspection without copying, pass `data_dir=SAMPLE_DATA_DIR` (imported from `backend.config`).

---

## 3. CSV Data Schemas

Coordinate between Member 1 and Member 2 before changing any column name or data format.

### `data/students.csv`

| Column | Type | Rules |
| :--- | :--- | :--- |
| `student_id` | `string` | Required, unique (case-insensitive), 3–20 chars (`^[A-Za-z0-9][A-Za-z0-9_-]{2,19}$`) |
| `full_name` | `string` | Required, 2–100 alphabetic characters (spaces, `.`, `'`, `-` allowed) |
| `email` | `string` | Required, unique, normalized lowercase, regex-validated |
| `phone_number` | `string` | Required, 10–15 digits (optional `+`, spaces, `-`, `()`); stored as text |
| `course` | `string` | Required, 2–100 chars |
| `semester` | `int` | Required, integer `1–12` |
| `section` | `string` | Required, 1–10 alphanumeric/hyphen chars (normalized uppercase) |
| `admission_date` | `string` | Required, valid calendar date in ISO `YYYY-MM-DD` format |

### `data/attendance.csv`

| Column | Type | Rules |
| :--- | :--- | :--- |
| `student_id` | `string` | Must exist in `students.csv` |
| `date` | `string` | ISO `YYYY-MM-DD`; `(student_id, date)` must be unique |
| `status` | `string` | `"Present"` or `"Absent"` (normalized case-insensitively) |
| `remarks` | `string` | Optional text up to 250 characters (defaults to `""`) |

### `data/marks.csv`

| Column | Type | Rules |
| :--- | :--- | :--- |
| `student_id` | `string` | Must exist in `students.csv` |
| `semester` | `int` | Integer `1–12`; `(student_id, semester, subject)` must be unique |
| `subject` | `string` | Required, 2–100 chars |
| `marks_obtained` | `float` | `0.0 <= marks_obtained <= max_marks` |
| `max_marks` | `float` | `> 0`; defaults to configured subject max marks in `backend/config.py` |

---

## 4. Academic Rules & Design Decisions

Centralized in `backend/config.py`:

- **Attendance Percentage:** `(Present Classes / Total Classes) × 100`, rounded to 2 decimal places. Returns `0.0` when a student has 0 recorded classes.
- **Attendance Shortage Threshold:** Defaults to `75.0%` (`DEFAULT_ATTENDANCE_THRESHOLD`) and can be overridden per call. Students with 0 recorded classes are excluded from shortage alerts by default (`include_zero_classes=False`) to avoid flagging newly admitted students before classes begin.
- **Subject Maximum Marks:** Configured in `SUBJECT_MAX_MARKS` (e.g., theory subjects `100.0`, lab subjects `50.0`), falling back to `DEFAULT_MAX_MARKS = 100.0` for unlisted subjects. Explicit `max_marks` overrides are allowed for unlisted subjects and validated against configured limits for listed subjects (pass a custom `subject_max_marks` mapping to change a listed subject's cap).
- **Grading Scale (`DEFAULT_GRADING_SCALE`, configurable per call):**
  - `A+`: `>= 90` | `A`: `>= 80` | `B+`: `>= 70` | `B`: `>= 60` | `C`: `>= 50` | `D`: `>= 40` | `F`: `< 40`
- **Student Deletion:** `delete_student(..., cascade=True)` pre-validates linked `attendance.csv` and `marks.csv` before modifying `students.csv` so corrupted linked files cannot leave orphaned records. Pass `cascade=False` to retain historical rows.
- **Safe CSV Writes & Export Security:** `utils/storage.py` writes to a temporary file in the same directory and swaps it via `os.replace()`. Missing CSVs are auto-created with headers; corrupted CSVs (including invalid scores like `max_marks <= 0`) raise `DataStorageError` rather than silently corrupting calculations. Report exports in `utils/reports.py` neutralize spreadsheet formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`) by default and refuse to overwrite core `data/*.csv` files.
- **Pandas/NumPy Interoperability:** Integer validators (`validate_semester`, `get_top_performers`) accept `numbers.Integral` scalars (including `numpy.int64` from DataFrames) and normalize them to standard Python `int`.

---

## 5. Exception Hierarchy (`backend/exceptions.py`)

- `EduTrackError` — base backend exception (`err.message`)
  - `ValidationError` — invalid format, missing field, or out-of-range value (`err.field` names the failing field when applicable)
  - `DuplicateRecordError` — duplicate student ID, email, `(student_id, date)` attendance, or `(student_id, semester, subject)` marks
  - `RecordNotFoundError` — unregistered student ID or missing attendance/marks record
  - `DataStorageError` — missing CSV (`auto_create=False`), corrupted CSV, or file I/O failure

---

## 6. Backend Function Reference

All functions that read or write CSV files accept an optional `data_dir: str | Path | None = None` override (defaults to `data/`).

### Module A — `backend/student.py`

- `add_student(student_data=None, *, student_id=..., full_name=..., email=..., phone_number=..., course=..., semester=..., section=..., admission_date=..., data_dir=None) -> dict` — validates and adds a student; raises `ValidationError`, `DuplicateRecordError`, `DataStorageError`.
- `get_all_students(*, course=None, semester=None, section=None, sort_by="student_id", data_dir=None) -> list[dict]` — lists students with optional filtering and sorting.
- `get_student_by_id(student_id, *, data_dir=None) -> dict` — fetches one student (case-insensitive); raises `ValidationError`, `RecordNotFoundError`.
- `search_students(query, *, data_dir=None) -> list[dict]` — case-insensitive partial match on `student_id` or `full_name` (returns `[]` for blank input).
- `update_student(student_id, updates, *, data_dir=None) -> dict` — partially updates fields (`student_id` cannot be modified); raises `ValidationError`, `RecordNotFoundError`, `DuplicateRecordError`.
- `delete_student(student_id, *, cascade=True, data_dir=None) -> bool` — removes a student and optionally linked attendance/marks rows; raises `ValidationError`, `RecordNotFoundError`.
- `student_exists(student_id, *, data_dir=None) -> bool` — checks whether a student ID is registered.

### Module B — `backend/attendance.py`

- `record_attendance(student_id, attendance_date, status, *, remarks="", data_dir=None) -> dict` — logs daily attendance; raises `ValidationError`, `RecordNotFoundError`, `DuplicateRecordError`.
- `record_bulk_attendance(records, *, overwrite=False, data_dir=None) -> list[dict]` — validates and saves a batch of daily records atomically.
- `update_attendance(student_id, attendance_date, status, *, remarks=None, data_dir=None) -> dict` — updates an existing `(student_id, date)` entry; preserves `remarks` when `None`.
- `get_student_attendance(student_id, *, start_date=None, end_date=None, data_dir=None) -> list[dict]` — returns attendance history sorted by `date`.
- `get_attendance_by_date(attendance_date, *, include_student_details=True, data_dir=None) -> list[dict]` — returns all records for a date, optionally joined with student profile fields.
- `calculate_attendance_percentage(student_id, *, start_date=None, end_date=None, data_dir=None) -> float` — returns attendance percentage (`0.0` if zero classes).
- `get_attendance_shortage_students(threshold=None, *, include_zero_classes=False, course=None, semester=None, section=None, start_date=None, end_date=None, data_dir=None) -> list[dict]` — lists students below `threshold`, sorted lowest percentage first, including `shortfall`.
- `get_attendance_summary(student_id=None, *, threshold=None, start_date=None, end_date=None, data_dir=None) -> dict` — returns either a single-student summary or a system-wide summary with per-student entries.

### Module C — `backend/marks.py`

- `add_marks(student_id, subject, marks_obtained, *, semester=None, max_marks=None, subject_max_marks=None, grading_scale=None, pass_percentage=40.0, data_dir=None) -> dict` — adds subject marks; raises `ValidationError`, `RecordNotFoundError`, `DuplicateRecordError`.
- `update_marks(student_id, subject, marks_obtained, *, semester=None, max_marks=None, subject_max_marks=None, grading_scale=None, pass_percentage=40.0, data_dir=None) -> dict` — updates an existing marks record.
- `get_student_marks(student_id, *, semester=None, grading_scale=None, pass_percentage=40.0, data_dir=None) -> list[dict]` — returns subject marks sorted by `(semester, subject)`.
- `calculate_total_marks(student_id, *, semester=None, data_dir=None) -> dict` — returns `total_marks_obtained`, `total_max_marks`, and `subject_count`.
- `calculate_percentage(marks_obtained, max_marks) -> float` — calculates percentage rounded to 2 decimal places (`0.0` for `0/0`).
- `calculate_student_percentage(student_id, *, semester=None, data_dir=None) -> float` — calculates overall percentage for a student (`0.0` if no marks exist).
- `calculate_grade(percentage, *, grading_scale=None) -> str` — assigns a grade using `DEFAULT_GRADING_SCALE` or a custom scale.
- `get_semester_result_summary(student_id, *, semester=None, grading_scale=None, pass_percentage=None, data_dir=None) -> dict` — full semester result with totals, percentage, grade, pass/fail status, failed subjects, and highest/lowest subject.
- `get_all_semester_results(*, semester=None, course=None, section=None, grading_scale=None, pass_percentage=None, data_dir=None) -> list[dict]` — semester results for all matching students sorted by percentage descending.

### Analytics & Reports — `backend/analytics.py`, `utils/reports.py`

- `get_dashboard_statistics(...) -> dict` / `get_class_overview(...) -> dict` — cohort totals, attendance averages/shortages, mean/median/highest/lowest/std marks %, pass rate, and grade distribution.
- `get_subject_statistics(...) -> list[dict]` / `get_subject_performance_summary(...) -> list[dict]` — per-subject average, highest, lowest marks and mean/median/min/max/std percentage and pass rate.
- `get_top_performers(limit=5, ...) -> list[dict]` — ranked top students with recorded marks.
- `get_at_risk_students(...) -> list[dict]` — students flagged for attendance shortage, low percentage, or failed subjects with `risk_reasons`.
- `get_course_distribution(...) -> list[dict]` — student counts grouped by course and semester.
- `generate_student_academic_report(student_id, ...) -> dict` — combined profile, attendance, marks, and standing summary.
- `format_student_report_text(report) -> str` — plain-text report card suitable for display or download.
- `report_rows_to_csv_string(rows, columns=None, sanitize_formulas=True) -> str` and `export_report_to_csv(rows, filepath, columns=None, sanitize_formulas=True) -> Path` — CSV export helpers with formula injection neutralization and core-data overwrite protection.

### Module D — `utils/storage.py`

- `ensure_csv_exists(filepath, columns) -> Path`
- `read_csv_safe(filepath, columns, dtypes=None, *, auto_create=True, recover_corrupted=False) -> pd.DataFrame`
- `write_csv_safe(filepath, df, columns) -> Path`
- `update_csv_safely(filepath, columns, updater, dtypes=None) -> pd.DataFrame`
- `backup_csv(filepath, backup_dir=None, suffix="bak") -> Path`
- `restore_csv(backup_path, target_path, columns, dtypes=None) -> pd.DataFrame`
- `recover_corrupted_csv(filepath, columns, dtypes=None) -> tuple[pd.DataFrame, Path | None]`
- `initialize_data_files(data_dir=None) -> dict[str, Path]` — ensures `students.csv`, `attendance.csv`, and `marks.csv` exist with valid headers without overwriting existing files.
- `load_sample_data(data_dir=None, *, sample_dir=None, overwrite=False) -> dict[str, Path]` — copies validated `sample_data/*.csv` into runtime `data/` without overwriting existing user records unless `overwrite=True`.

> For full parameter types, exception details, and a Streamlit integration cookbook, see [BACKEND_INTEGRATION.md](BACKEND_INTEGRATION.md).

---

## 7. Integration Guide for Member 2 (`app.py`)

Import functions directly from their respective modules:

```python
import streamlit as st
from backend.attendance import get_attendance_shortage_students, record_bulk_attendance
from backend.analytics import get_class_overview
from backend.config import configure_logging
from backend.exceptions import DuplicateRecordError, EduTrackError, ValidationError
from backend.marks import add_marks, get_semester_result_summary
from backend.student import add_student, get_all_students
from utils.reports import format_student_report_text, generate_student_academic_report

configure_logging()

try:
    student = add_student(
        student_id=sid,
        full_name=name,
        email=email,
        phone_number=phone,
        course=course,
        semester=semester,
        section=section,
        admission_date=admission_date,  # accepts datetime.date from st.date_input()
    )
    st.success(f"Registered {student['full_name']} ({student['student_id']})")
except ValidationError as err:
    st.error(f"Validation error ({err.field}): {err.message}")
except DuplicateRecordError as err:
    st.warning(err.message)
except EduTrackError as err:
    st.error(err.message)

st.dataframe(get_all_students(), use_container_width=True)

report = generate_student_academic_report("STU2026001")
st.download_button(
    "Download Report Card",
    data=format_student_report_text(report),
    file_name=f"{report['student']['student_id']}_report.txt",
    mime="text/plain",
)
```

---

## 8. Known Limitations & Project Status

- **Backend verification status:** Verified with Python 3.14.7 (`pandas 3.0.5`, `numpy 2.5.2`, `pytest 9.1.1`) — all 92 Pytest cases pass (`92 passed in 4.29s`) and all 12 steps of `verify_backend.py` pass with zero Streamlit coupling and verified `sample_data/` integrity.
- **Single-process CSV storage:** Atomic replacement (`os.replace`) prevents half-written files on a single machine, but CSV storage is not intended for concurrent multi-server writes without external file locking.
- **Frontend integration pending:** `app.py` is owned by Member 2 and has not been created yet, so end-to-end Streamlit UI integration still needs to be verified once `app.py` is added.
- **AI-assistance disclosure:** If your institution requires disclosure, note that an AI coding assistant helped scaffold, refactor, and document the backend modules, synthetic CSV fixtures, and unit tests; both team members should review, run, and be able to explain every module they submit.
