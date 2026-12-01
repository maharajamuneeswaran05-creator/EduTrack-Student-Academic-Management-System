# EduTrack — Frontend Integration Documentation (Member 2)

**Project:** EduTrack – Student Academic Management System  
**Course:** Programming in Python (E1UA304C), Galgotias University  
**Owner:** Member 2 (Frontend Developer & Backend Integration Engineer)  
**Frontend Stack:** Python 3, Streamlit, Pandas, NumPy, Matplotlib

---

## 1. Architecture Overview

The Streamlit frontend is structured as a thin, modular presentation layer that treats Member 1's backend (`backend/` and `utils/`) as the **single source of truth** for validation, persistence, business rules, analytics, and report generation.

```text
EduTrack/
├── .streamlit/
│   └── config.toml          # Academic color theme & telemetry settings (no secrets)
├── app.py                   # Entry point: page config, logging, safe CSV init, sidebar nav, error boundary
├── frontend/
│   ├── __init__.py          # Package marker
│   ├── helpers.py           # Error formatting, option labels, remarks formatting, DataFrame/comparison helpers
│   ├── charts.py            # Matplotlib chart builders (Agg backend, auto-closed figures)
│   └── pages.py             # 6 modular page renderers wired to Member 1's backend
├── tests/
│   └── test_frontend.py     # Helper/chart unit tests + headless Streamlit AppTest E2E tests
├── FRONTEND_INTEGRATION.md  # This document
└── USER_GUIDE.md            # End-user navigation and operation guide
```

### Design Rules Enforced
- **Zero backend rewrites:** None of Member 1's files in `backend/` or `utils/` were modified.
- **Zero direct CSV I/O in UI code:** Every read, write, search, summary, and export flows through Member 1's functions (`backend.*`, `utils.storage`, `utils.reports`).
- **No machine learning:** All charts and metrics use strictly descriptive statistics (`Pandas` + `NumPy` + `Matplotlib`).
- **Non-destructive startup:** `app.py` calls `utils.storage.initialize_data_files()` on startup, creating missing runtime CSVs with valid headers only and never overwriting existing records.

---

## 2. Backend Functions Integrated by Page

| Frontend Page / Area | Backend Functions Integrated |
| :--- | :--- |
| **App Startup & Sidebar** ([app.py](file:///d:/Edutrack/app.py)) | `backend.config.configure_logging`, `DEFAULT_ATTENDANCE_THRESHOLD`, `backend.student.get_all_students`, `utils.storage.initialize_data_files`, `utils.storage.load_sample_data` |
| **A. Dashboard** (`render_dashboard`) | `backend.analytics.get_dashboard_statistics`, `get_top_performers`, `get_at_risk_students`, `get_subject_statistics`, `backend.attendance.get_attendance_summary`, `get_attendance_shortage_students` |
| **B. Student Management** (`render_student_management`) | `backend.student.add_student`, `get_all_students`, `get_student_by_id`, `search_students`, `update_student`, `delete_student` |
| **C. Attendance Management** (`render_attendance_management`) | `backend.student.get_all_students`, `backend.attendance.record_attendance`, `record_bulk_attendance`, `update_attendance`, `get_student_attendance`, `get_attendance_by_date`, `calculate_attendance_percentage`, `get_attendance_shortage_students`, `get_attendance_summary`, `get_subject_attendance_summary` |
| **D. Marks Management** (`render_marks_management`) | `backend.config.SUBJECT_MAX_MARKS`, `DEFAULT_MAX_MARKS`, `get_subject_max_marks`, `backend.marks.add_marks`, `update_marks`, `get_student_marks`, `calculate_total_marks`, `calculate_student_percentage`, `calculate_grade`, `get_semester_result_summary`, `get_all_semester_results`, `backend.analytics.get_subject_statistics` |
| **E. Academic Analytics** (`render_academic_analytics`) | `backend.analytics.get_class_overview`, `get_subject_performance_summary`, `get_top_performers`, `get_at_risk_students`, `get_course_distribution`, `backend.attendance.get_attendance_summary`, `backend.marks.get_all_semester_results` |
| **F. Reports & Exports** (`render_reports_and_exports`) | `utils.reports.generate_student_academic_report`, `format_student_report_text`, `report_rows_to_csv_string`, `backend.student.get_all_students`, `backend.attendance.get_student_attendance`, `get_attendance_summary`, `get_attendance_shortage_students`, `backend.marks.get_student_marks`, `get_all_semester_results`, `backend.analytics.get_subject_statistics`, `get_at_risk_students` |

---

## 3. Exception Handling & User Feedback Strategy

Centralized in `frontend/helpers.py::format_backend_error()` and `display_backend_error()`:

| Exception Type | UI Rendering | Behavior |
| :--- | :--- | :--- |
| `ValidationError` | `st.error` | Displays field-specific message (e.g., `Invalid email: ...`). |
| `DuplicateRecordError` | `st.warning` | Alerts user to duplicate student ID, email, `(student, date)`, or `(student, semester, subject)`. |
| `RecordNotFoundError` | `st.warning` | Alerts user when a target student or record does not exist. |
| `DataStorageError` | `st.error` | Logs error and shows a clear storage banner without exposing raw tracebacks. |
| `EduTrackError` | `st.error` | Catch-all handler for any other backend domain error. |
| Unexpected `Exception` | `st.error` | Logs full stack trace to `edutrack.frontend` logger and displays a safe generic message (`.streamlit/config.toml` also sets `showErrorDetails = false`). |

Successful mutations store a flash tuple `(level, message)` in `st.session_state["flash_message"]` before calling `st.rerun()`, guaranteeing immediate UI refresh of metrics, dropdowns, and tables while preserving user confirmation banners.

---

## 4. Backend Schema Alignment Notes

1. **Subject Selection in Attendance Management:**
   - Member 1's `backend/attendance.py` stores daily attendance keyed by `(student_id, date)` with columns `student_id, date, status, remarks`.
   - To satisfy the frontend workflow of selecting a subject alongside student and date **without altering Member 1's CSV schema or breaking backend tests**, the UI provides a Subject / Session Context selector whose choice is formatted cleanly into `remarks` via `frontend.helpers.format_attendance_remarks()` (e.g., `[Python Programming] Lab session`, truncated to `MAX_REMARKS_LENGTH = 250`).
   - Because backend uniqueness is enforced per `(student_id, date)`, recording a second entry for the same student and date raises `DuplicateRecordError` and prompts the user to use the **Update Existing Attendance** form or **Bulk Daily Roll Call** with overwrite enabled.
2. **Configured Subject Maximum Marks:**
   - Subjects listed in `backend.config.SUBJECT_MAX_MARKS` (e.g., theory `100.0`, labs `50.0`) display their configured cap automatically and pass `max_marks=None` to `add_marks()` / `update_marks()` so backend enforcement remains authoritative.
   - Selecting `Custom Subject...` reveals custom subject name and maximum marks inputs for unlisted subjects.
3. **Sample Data vs. Runtime Data:**
   - Runtime CSVs live in `data/` (git-ignored via `.gitignore`).
   - Bundled synthetic datasets live in `sample_data/` (tracked in Git).
   - Clicking **Load Sample Data** in the sidebar calls `load_sample_data(overwrite=False)`, seeding `data/` only when no user records exist and refusing to overwrite populated runtime data.

---

## 5. Testing & Verification Harness

Frontend tests live in `tests/test_frontend.py` and run under Pytest alongside all 92 Member 1 backend tests:

- **Automatic test isolation:** `tests/conftest.py` (`autouse=True`) redirects `backend.config.DEFAULT_DATA_DIR` to pytest's `tmp_path` before every test, so headless `streamlit.testing.v1.AppTest` runs never touch `data/` or `sample_data/`.
- **Commands:**
  ```bash
  py -m pytest -v --tb=short
  py verify_backend.py
  streamlit run app.py
  ```

---

## 6. Known Limitations

- **Per-day attendance granularity:** The backend schema supports one attendance record per student per calendar date (subject context is stored inside `remarks`). Supporting multiple independent subject lectures on the same date would require a coordinated Member 1 + Member 2 schema migration adding a `subject` key column to `attendance.csv`.
- **Single-user CSV concurrency:** Atomic writes (`os.replace`) protect single-machine integrity, but local CSV files are not intended for concurrent multi-user server deployments.
- **No authentication / RBAC:** Designed for single-operator academic demonstration per E1UA304C course scope.
