"""Shared pytest fixtures ensuring complete isolation from real application CSVs."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

# Ensure project root is importable regardless of how pytest is invoked.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import backend.config as config
from backend.student import add_student


@pytest.fixture(autouse=True)
def _isolate_default_data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Redirect DEFAULT_DATA_DIR to a temporary folder for every test.

    Guarantees no test can ever accidentally read or modify ``data/*.csv``.
    """
    isolated = tmp_path / "default_data"
    isolated.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(config, "DEFAULT_DATA_DIR", isolated)
    return isolated


@pytest.fixture
def temp_data_dir(tmp_path: Path) -> Path:
    """Explicit isolated directory for test CSV persistence."""
    data_dir = tmp_path / "test_data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


@pytest.fixture
def sample_student_data() -> dict[str, Any]:
    """Synthetic valid student payload."""
    return {
        "student_id": "STU2026101",
        "full_name": "Priya Kulkarni",
        "email": "priya.kulkarni@example.edu",
        "phone_number": "+91-9876543210",
        "course": "B.Tech Computer Science",
        "semester": 3,
        "section": "A",
        "admission_date": "2025-08-01",
    }


@pytest.fixture
def registered_students(temp_data_dir: Path) -> list[dict[str, Any]]:
    """Populate three synthetic students in ``temp_data_dir``."""
    payloads = [
        {
            "student_id": "STU001",
            "full_name": "Alice Thomas",
            "email": "alice.thomas@example.edu",
            "phone_number": "9876500001",
            "course": "B.Tech Computer Science",
            "semester": 3,
            "section": "A",
            "admission_date": "2025-08-01",
        },
        {
            "student_id": "STU002",
            "full_name": "Bharath Rao",
            "email": "bharath.rao@example.edu",
            "phone_number": "+91-9876500002",
            "course": "B.Tech Computer Science",
            "semester": 3,
            "section": "B",
            "admission_date": "2025-08-02",
        },
        {
            "student_id": "STU003",
            "full_name": "Clara D'Souza",
            "email": "clara.dsouza@example.edu",
            "phone_number": "9876500003",
            "course": "BCA",
            "semester": 5,
            "section": "A",
            "admission_date": "2024-08-10",
        },
    ]
    return [add_student(p, data_dir=temp_data_dir) for p in payloads]
