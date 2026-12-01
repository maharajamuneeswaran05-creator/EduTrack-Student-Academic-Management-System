# EduTrack — Student Academic Management System

**Course:** Programming in Python (E1UA304C) — Galgotias University (2026–2027)  
**Team Size:** 2 Members (Member 1: Backend & QA | Member 2: Streamlit Frontend & Integration)

EduTrack is a complete Python-only Student Academic Management System built with **Python 3, Streamlit, Pandas, NumPy, Matplotlib, Regular Expressions (`re`), CSV storage, and Pytest** (without Machine Learning or external database servers).

---

## 1. Project Overview & Objectives

Academic departments often track student profiles, daily attendance, and subject-wise marks across disconnected spreadsheets. EduTrack consolidates these workflows into one clean, validated Python application:

- **Centralized Student Directory:** Register, search, filter, update, inspect profiles, and safely delete student records with strict regex validation and duplicate prevention.
- **Reliable Attendance Tracking:** Log individual or bulk daily attendance, track subject/session context, compute exact attendance percentages, and flag shortages against configurable thresholds.
- **Automated Marks & Grading:** Record and update subject-wise examination marks with configured maximum score enforcement, automatic percentages, letter grades (`A+` to `F`), and semester pass/fail summaries.
- **Descriptive Academic Analytics:** Visualize class averages, medians, standard deviations, pass rates, grade distributions, subject-wise benchmarks, top performers, at-risk students, and attendance-vs-performance comparisons.
- **Safe Persistence & Reporting:** Use atomic CSV writes (`os.replace`), corruption detection/recovery, formula-injection-safe CSV exports, and printable student academic report cards.

---

## 2. Key Features

### Backend (`backend/`, `utils/`)
- **Student Management (`backend/student.py`):** Full CRUD, case-insensitive lookup/search, filtering, sorting, email/ID uniqueness, and pre-validated cascade deletion.
- **Attendance Management (`backend/attendance.py`):** Daily and atomic bulk attendance, updates, date-range queries, percentage calculation (`0.0` for 0 classes), shortage alerts, student summaries, and subject/session attendance summaries.
- **Marks & Grading (`backend/marks.py`):** Subject marks entry/update, configured theory (`100.0`) & lab (`50.0`) caps, percentage & grade computation, and individual/cohort semester result summaries.
- **Descriptive Analytics (`backend/analytics.py`):** Cohort overview KPIs, subject statistics, ranked top performers, multi-factor at-risk student identification, and course/semester enrollment distribution.
- **Storage & Reports (`utils/storage.py`, `utils/reports.py`):** Atomic temp-file CSV replacement, dtype validation, corruption backup/recovery, safe `sample_data/` seeding (`overwrite=False` default), text academic report cards, and formula-safe CSV exports.

### Streamlit Frontend (`app.py`, `frontend/`)
1. **Dashboard:** Executive KPI cards, Subject-wise Performance and Attendance Overview charts, Top Performers, Low Attendance alerts, and Needs Academic Attention tables.
2. **Student Management:** Searchable/filterable directory, live Student Profile Inspector, Registration form, Update form, and confirmation-gated Delete flow.
3. **Attendance Management:** Single-student record/update forms with Subject/Session context, Bulk Daily Roll Call, Student Attendance History, Daily Register by Date, Shortage alerts, and Subject/Session summary tables & charts.
4. **Marks Management:** Configured & custom subject marks entry/update, Student Academic Performance breakdown with charts, and class-wide semester results.
5. **Academic Analytics:** Cohort filters, 8 descriptive KPI cards, Grade Distribution, Course/Semester Distribution, Subject-wise Analytics, Attendance vs. Academic Performance scatter plot (with descriptive Pearson $r$), Top Performers, and At-Risk Students.
6. **Reports & Exports:** Individual Student Report Card preview & `.txt`/`.csv` downloads, plus expandable previews and formula-safe CSV download buttons for Students, Attendance, Marks, Semester Results, Subject Analytics, and At-Risk Students.

---

## 3. Technology Stack

| Layer | Technology |
| :--- | :--- |
| Language | Python 3.10+ (verified on Python 3.14.7) |
| Frontend UI | Streamlit (`streamlit>=1.32.0`) |
| Data Processing | Pandas (`pandas>=2.0.0`), NumPy (`numpy>=1.24.0`) |
| Visualizations | Matplotlib (`matplotlib>=3.8.0`) |
| Input Validation | Python Standard Library (`re`, `datetime`, `numbers`) |
| Persistence | Local CSV files with atomic replacement (`os.replace`) |
| Automated Testing | Pytest (`pytest>=8.0.0`) + `streamlit.testing.v1.AppTest` |

---

## 4. Project Architecture

EduTrack uses a strict, acyclic layered architecture so the backend stays completely independent of Streamlit and all business rules live in one place:

```text
┌────────────────────────────────────────────────────────────────┐
│  Presentation Layer (Member 2): app.py + frontend/             │
│  Sidebar Navigation • Forms • Tables • Matplotlib Charts       │
└───────────────────────────────┬────────────────────────────────┘
                                │ Direct Python Function Calls
┌───────────────────────────────▼────────────────────────────────┐
│  Application & Analytics Layer (Member 1): backend/            │
│  student.py • attendance.py • marks.py • analytics.py          │
│  validation.py (regex) • config.py • exceptions.py             │
└───────────────────────────────┬────────────────────────────────┘
                                │ Validated DataFrames & Reports
┌───────────────────────────────▼────────────────────────────────┐
│  Storage & Reporting Layer (Member 1): utils/                  │
│  storage.py (atomic CSV I/O) • reports.py (formula-safe export)│
└───────────────────────────────┬────────────────────────────────┘
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
  data/*.csv (runtime, git-ignored)     sample_data/*.csv (synthetic, tracked)
```

---

## 5. Folder Structure

```text
EduTrack/
├── .streamlit/
│   └── config.toml                # Academic theme and Streamlit client settings
├── app.py                         # Streamlit dashboard entry point (Member 2)
├── frontend/
│   ├── __init__.py                # Package marker
│   ├── helpers.py                 # Error formatting, option labels, and data helpers
│   ├── charts.py                  # Matplotlib visualization builders
│   └── pages.py                   # Six modular Streamlit page renderers
├── backend/
│   ├── __init__.py                # Package marker (no circular imports)
│   ├── config.py                  # Paths, CSV schemas, academic rules, logging
│   ├── exceptions.py              # Custom EduTrackError exception hierarchy
│   ├── validation.py              # Regex and domain input validators
│   ├── student.py                 # Module A: Student CRUD & search
│   ├── attendance.py              # Module B: Attendance tracking, shortages & summaries
│   ├── marks.py                   # Module C: Marks, percentages, grades & results
│   └── analytics.py               # Descriptive cohort and subject analytics
├── utils/
│   ├── __init__.py                # Package marker
│   ├── storage.py                 # Module D: Atomic CSV I/O, backup, recovery, sample seeding
│   └── reports.py                 # Report cards and formula-safe CSV exports
├── sample_data/
│   ├── students.csv               # Synthetic sample student records (tracked in Git)
│   ├── attendance.csv             # Synthetic sample attendance records (tracked in Git)
│   └── marks.csv                  # Synthetic sample marks records (tracked in Git)
├── data/
│   └── .gitkeep                   # Runtime CSV directory (runtime data/*.csv git-ignored)
├── tests/
│   ├── conftest.py                # Isolated tmp_path fixtures (never touches data/ or sample_data/)
│   ├── test_validation.py         # Regex and domain validation tests
│   ├── test_storage.py            # CSV safety, corruption recovery, and sample loader tests
│   ├── test_student.py            # Student CRUD tests
│   ├── test_attendance.py         # Attendance and shortage tests
│   ├── test_marks.py              # Marks, grading, analytics, and report tests
│   ├── test_integration.py        # End-to-end backend lifecycle integration test
│   └── test_frontend.py           # Frontend helper, chart, and Streamlit AppTest E2E tests
├── verify_backend.py              # Standalone 12-step backend verification script
├── requirements.txt               # Project dependencies
├── .gitignore                     # Excludes caches, venvs, secrets, and runtime CSVs
├── README.md                      # Main project documentation (this file)
├── USER_GUIDE.md                  # Step-by-step end-user guide
├── BACKEND_INTEGRATION.md         # Complete Python backend API contract
├── FRONTEND_INTEGRATION.md        # Frontend-to-backend integration guide
└── HANDOVER.md                    # Member 1 backend verification and handover record
```

---

## 6. Installation Instructions

### Prerequisites
- Python 3.10 or higher

### Setup Steps
```cmd
cd /d D:\Edutrack
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

*(On Windows setups where `python` resolves to a restricted Microsoft Store alias, replace `python` with the Windows Python launcher `py`: e.g. `py -m pip install -r requirements.txt`.)*

---

## 7. Startup Instructions

Run the Streamlit web application from the project root:

```cmd
streamlit run app.py
```

Or via Python on Windows if `Scripts` is not on `%PATH%`:

```cmd
py -m streamlit run app.py
```

Open `http://localhost:8501` in your browser.

### Sample Data vs. Runtime Data
- **Runtime Data (`data/`):** Automatically initialized with empty valid CSV headers on first launch without overwriting existing records. Ignored by `.gitignore` so live/local records are never accidentally committed.
- **Synthetic Sample Data (`sample_data/`):** Contains synthetic `@example.edu` demonstration records committed to Git. Click **Load Sample Data** in the sidebar (or call `utils.storage.load_sample_data()`) to seed an empty `data/` directory; existing user data is never overwritten when `overwrite=False`.

---

## 8. Screenshots

> *No fabricated screenshots are included in this repository. Capture genuine screenshots after launching `streamlit run app.py` and save them under `docs/screenshots/` to populate the slots below:*

- **Dashboard Overview:** `<!-- Add screenshot: docs/screenshots/dashboard.png -->`
- **Student Management & Profile Inspector:** `<!-- Add screenshot: docs/screenshots/students.png -->`
- **Attendance Management & Shortages:** `<!-- Add screenshot: docs/screenshots/attendance.png -->`
- **Marks Management & Semester Results:** `<!-- Add screenshot: docs/screenshots/marks.png -->`
- **Academic Analytics:** `<!-- Add screenshot: docs/screenshots/analytics.png -->`
- **Reports & CSV Exports:** `<!-- Add screenshot: docs/screenshots/reports.png -->`

---

## 9. Testing Instructions

All automated tests run against isolated `tmp_path` directories via `tests/conftest.py` and never modify `data/` or `sample_data/`.

```cmd
# Run the complete backend + frontend + integration test suite
py -m pytest -v --tb=short

# Run only Member 1 backend regression tests
py -m pytest --ignore=tests/test_frontend.py -v --tb=short

# Run only Member 2 frontend & AppTest E2E tests
py -m pytest tests/test_frontend.py -v --tb=short

# Run independent 12-step backend verification script
py verify_backend.py
```

---

## 10. Team Responsibilities

- **Member 1 — Backend & QA Engineer:** Designed CSV schemas and centralized academic rules (`backend/config.py`), custom exceptions (`backend/exceptions.py`), regex validators (`backend/validation.py`), Student/Attendance/Marks/Analytics modules (`backend/*.py`), atomic CSV storage & corruption recovery (`utils/storage.py`), report generation & formula-safe exports (`utils/reports.py`), synthetic sample datasets (`sample_data/`), 92 backend Pytest cases, and `verify_backend.py`.
- **Member 2 — Frontend & Integration Engineer:** Built the Streamlit dashboard (`app.py`), modular page renderers (`frontend/pages.py`), error/data helpers (`frontend/helpers.py`), Matplotlib visualizations (`frontend/charts.py`), Streamlit theme configuration (`.streamlit/config.toml`), frontend & headless `AppTest` integration tests (`tests/test_frontend.py`), `FRONTEND_INTEGRATION.md`, and `USER_GUIDE.md`.

---

## 11. Additional Documentation

- [USER_GUIDE.md](USER_GUIDE.md) — Step-by-step instructions for using every screen and export.
- [BACKEND_INTEGRATION.md](BACKEND_INTEGRATION.md) — Complete backend function signatures, exceptions, and cookbook.
- [FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md) — Frontend architecture, backend wiring map, and schema notes.
- [HANDOVER.md](HANDOVER.md) — Member 1 backend audit checklist and handover record.

---

## 12. Known Limitations & Future Enhancements

### Current Limitations
- **Daily attendance key:** `attendance.csv` enforces one record per `(student_id, date)`; subject/session context is recorded inside `remarks` (`[Subject] ...`) and summarized via `get_subject_attendance_summary()`.
- **Single-user local CSV storage:** Atomic `os.replace` writes protect single-machine integrity, but local CSV files are not intended for concurrent multi-server deployments.
- **No login/RBAC:** Scoped as a single-operator university project without user authentication.

### Future Enhancements
- Multi-lecture per-day attendance schema (adding an explicit `subject` key column to `attendance.csv` or migrating to SQLite).
- Role-based faculty and administrator logins using hashed credentials.
- Printable PDF transcript export alongside existing `.txt` and `.csv` report exports.
- Bulk CSV student import wizard with row-by-row validation previews.
