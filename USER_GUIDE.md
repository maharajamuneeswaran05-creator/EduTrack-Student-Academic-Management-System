# EduTrack — User Guide

Welcome to **EduTrack – Student Academic Management System**, a Python and Streamlit application for managing student profiles, daily attendance, examination marks, academic analytics, and downloadable reports.

---

## 1. Installation & Setup

### Prerequisites
- Python 3.10 or higher

### Install Dependencies
From the project root (`D:\Edutrack`):

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

This installs `pandas`, `numpy`, `matplotlib`, `streamlit`, and `pytest`.

*(On Windows setups where `python` resolves to a restricted Microsoft Store alias, use the `py` launcher: `py -m pip install -r requirements.txt`.)*

---

## 2. Starting the Application

Run the Streamlit server from the project root:

```cmd
streamlit run app.py
```

If `streamlit` is not on your `%PATH%` on Windows, launch it via Python:

```cmd
py -m streamlit run app.py
```

Streamlit will open the dashboard automatically in your browser (default URL: `http://localhost:8501`).

---

## 3. First-Time Setup & Sample Data

- On startup, EduTrack creates empty runtime CSV files in `data/` if they do not exist. **Existing records are never overwritten automatically.**
- To explore the dashboard immediately with synthetic demonstration records, click **Load Sample Data** in the left sidebar. This copies `sample_data/*.csv` into `data/` only when `data/` has no existing records.
- Use the **Attendance Threshold (%)** input in the sidebar (default `75.0%`) to adjust shortage alerts dynamically across all pages.

---

## 4. Navigation & Features

Use the **Navigation** menu in the left sidebar to switch between the six pages:

### A. Dashboard
- View key metrics: Registered Students, Total Attendance Records, Average Attendance %, Average Academic Score, and Pass Rate.
- Inspect side-by-side **Subject-wise Performance** and **Attendance Overview** charts.
- Review tabbed tables for **Top Performers**, **Low Attendance** alerts, and **Needs Academic Attention** students.

### B. Student Management
- **Directory & Search:** Search students by ID or full name, filter by Course, Semester, or Section, sort by any column, and inspect complete individual profiles (contact details, attendance %, and academic standing) using the **Student Profile Inspector**.
- **Add Student:** Register a new student with backend regex validation (Student ID, Full Name, unique Email, 10–15 digit Phone, Course, Semester 1–12, Section, and Admission Date).
- **Update Student:** Select a student to edit profile details (`student_id` remains immutable).
- **Delete Student:** Select a student, choose whether to cascade-delete linked attendance/marks records, check the explicit confirmation box, and click **Delete Student Permanently**.

### C. Attendance Management
- **Record & Update Attendance:**
  - Record daily `Present` or `Absent` attendance for a student, date, optional Subject / Session context (stored inside `remarks`), and notes.
  - Modify an existing `(student, date)` record using **Update Existing Attendance**.
  - Mark the entire class in one submission using the **Bulk Daily Roll Call** expander.
- **History & Daily Register:** View a student's attendance percentage, Present/Absent totals, standing against the threshold, optional date-range history, and the full register for any selected date.
- **Shortages & Visualizations:** View shortage alerts (optionally including students with zero classes), Attendance Overview & Present-vs-Absent charts, and the **Subject / Session-wise Attendance Summary** table.

### D. Marks Management
- **Enter / Update Marks:** Select a student, subject (from configured subjects in `backend/config.py` or `Custom Subject...`), semester, and marks obtained, then choose **Add New Marks Record** or **Update Existing Marks Record**. Configured caps (e.g., `100.0` for theory, `50.0` for labs) are enforced automatically.
- **Student Academic Performance:** View total marks, overall percentage, letter grade (`A+` through `F`), Pass/Fail status, highest/lowest subjects, subject table, and score breakdown chart.
- **All Results & Subject Charts:** Compare all student semester results and view class-wide subject averages.

### E. Academic Analytics
- Filter by Course, Semester, Section, and custom Marks Risk Threshold (%).
- Review class-level mean, median, highest, lowest, standard deviation, pass rate, and average attendance.
- Explore **Grade Distribution**, **Course & Semester Distribution**, **Subject-wise Analytics**, **Attendance vs. Academic Performance** scatter plot (with descriptive Pearson correlation $r$), **Top Performers**, and **At-Risk Students**.

### F. Reports & Exports
- **Individual Student Academic Report Card:** Generate a complete profile, attendance, marks, and standing report via `utils/reports.py`, preview it on screen, and download as `.txt` (plus subject marks as `.csv`).
- **Bulk CSV Data Exports:** Expand any **Preview** panel to inspect rows on screen, then download formula-safe CSV exports for Student Records, Attendance Records, Attendance Summary, Attendance Shortages, Subject Marks Records, Semester Results Summary, Subject Analytics, and At-Risk Students.

---

## 5. Running Automated Tests

Run all backend and frontend tests without affecting your `data/` files:

```cmd
py -m pytest -v --tb=short
py verify_backend.py
```

---

## 6. Troubleshooting & Limitations

- **Duplicate attendance on the same date:** EduTrack tracks one attendance entry per student per date; use **Update Existing Attendance** (or **Bulk Daily Roll Call** with overwrite enabled) to revise a date's entry.
- **Marks rejected as out of range:** Check the configured maximum marks shown above the marks form (lab subjects are capped at `50.0`, theory subjects at `100.0`).
- **Corrupted CSV warning:** If a file in `data/` was manually edited into an invalid format, EduTrack displays a safe storage error rather than crashing. Restore from a valid backup or remove/recover the corrupted file using `utils/storage.py`.
- **Single-user design:** CSV persistence is suited for local or classroom desktop usage rather than concurrent multi-user web hosting.
