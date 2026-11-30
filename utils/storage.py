"""Safe CSV storage utilities using pandas and atomic file replacement."""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np
import pandas as pd

import backend.config as config
from backend.config import get_logger
from backend.exceptions import DataStorageError

logger = get_logger("storage")


def _empty_dataframe(
    columns: Sequence[str],
    dtypes: Mapping[str, Any] | None = None,
) -> pd.DataFrame:
    col_list = list(columns)
    if not dtypes:
        return pd.DataFrame(columns=col_list)
    data = {
        col: pd.Series(dtype=dtypes.get(col, "object"))
        for col in col_list
    }
    return pd.DataFrame(data, columns=col_list)


def _atomic_write_text(filepath: Path, text: str) -> None:
    """Write to a temp file in the same directory and swap via os.replace to prevent partial writes."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=str(filepath.parent),
            prefix=f".{filepath.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(text)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, filepath)
    except OSError as exc:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise DataStorageError(f"Failed to write file '{filepath}': {exc}") from exc


def _parse_numeric_column(series: pd.Series, column: str, *, integer_only: bool) -> pd.Series:
    numeric = pd.to_numeric(series, errors="raise")
    if numeric.isna().any() or not np.isfinite(numeric.to_numpy(dtype=float)).all():
        raise ValueError(f"Missing or non-finite value in column '{column}'")
    if integer_only and (numeric % 1 != 0).any():
        raise ValueError(f"Non-integer value in integer column '{column}'")
    return numeric


def append_rows(
    df: pd.DataFrame,
    rows: Sequence[Mapping[str, Any]],
    columns: Sequence[str],
    dtypes: Mapping[str, Any] | None = None,
) -> pd.DataFrame:
    """Append dict rows to a DataFrame while preserving column order and dtypes."""
    new_df = pd.DataFrame(list(rows), columns=list(columns))
    if dtypes:
        for col, dtype in dtypes.items():
            if col in new_df.columns:
                new_df[col] = new_df[col].astype(dtype)
    if df.empty:
        return new_df
    return pd.concat([df, new_df], ignore_index=True)


def ensure_csv_exists(filepath: str | Path, columns: Sequence[str]) -> Path:
    """Create an empty CSV with the given header columns if it does not already exist.

    Args:
        filepath: Path to the CSV file.
        columns: Required column headers.

    Returns:
        Resolved file path.

    Raises:
        DataStorageError: If ``columns`` is empty or writing fails.
    """
    path = Path(filepath)
    col_list = list(columns)
    if not col_list:
        raise DataStorageError("CSV schema must define at least one column.")

    if not path.exists():
        write_csv_safe(path, pd.DataFrame(columns=col_list), col_list)
        logger.info("Created missing CSV file '%s'", path)
    return path


_BACKUP_SUFFIX_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")


def backup_csv(
    filepath: str | Path,
    backup_dir: str | Path | None = None,
    suffix: str = "bak",
) -> Path:
    """Save a timestamped backup copy of an existing CSV file.

    Args:
        filepath: Existing CSV file path.
        backup_dir: Optional directory for the backup (defaults to source folder).
        suffix: Safe filename suffix (alphanumeric, '.', '_', '-').

    Returns:
        Path to the backup file.

    Raises:
        DataStorageError: If the source file is missing, ``suffix`` is unsafe, or copying fails.
    """
    src = Path(filepath)
    if not src.exists():
        raise DataStorageError(f"Cannot back up missing file '{src}'.")
    if (
        not isinstance(suffix, str)
        or not _BACKUP_SUFFIX_PATTERN.fullmatch(suffix)
        or ".." in suffix
    ):
        raise DataStorageError(f"Invalid backup suffix '{suffix}'.")

    dest_dir = Path(backup_dir) if backup_dir is not None else src.parent
    dest_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = dest_dir / f"{src.name}.{timestamp}.{suffix}"
    try:
        shutil.copy2(src, dest)
    except OSError as exc:
        raise DataStorageError(f"Failed to back up '{src}' to '{dest}': {exc}") from exc

    logger.info("Backed up '%s' to '%s'", src, dest)
    return dest


def restore_csv(
    backup_path: str | Path,
    target_path: str | Path,
    columns: Sequence[str],
    dtypes: Mapping[str, Any] | None = None,
) -> pd.DataFrame:
    """Validate a backup CSV against schema/dtypes and atomically restore it to ``target_path``.

    If ``backup_path`` is missing or corrupted, ``target_path`` is left untouched.

    Args:
        backup_path: Path to an existing backup CSV file.
        target_path: Destination CSV path to restore.
        columns: Required column names in order.
        dtypes: Optional pandas dtype mapping for validation.

    Returns:
        The validated DataFrame restored to ``target_path``.

    Raises:
        DataStorageError: If ``backup_path`` is missing, invalid, or writing fails.
    """
    restored_df = read_csv_safe(
        backup_path,
        columns,
        dtypes=dtypes,
        auto_create=False,
        recover_corrupted=False,
    )
    write_csv_safe(target_path, restored_df, columns)
    logger.info("Restored '%s' from backup '%s'", target_path, backup_path)
    return restored_df


def recover_corrupted_csv(
    filepath: str | Path,
    columns: Sequence[str],
    dtypes: Mapping[str, Any] | None = None,
) -> tuple[pd.DataFrame, Path | None]:
    """Back up a corrupted CSV file and recreate it with an empty valid header.

    Returns:
        Tuple of ``(empty_dataframe, backup_path)``.
    """
    path = Path(filepath)
    backup_path = backup_csv(path, suffix="corrupted.bak") if path.exists() else None
    empty_df = _empty_dataframe(columns, dtypes=dtypes)
    write_csv_safe(path, empty_df, columns)
    logger.warning("Recovered corrupted CSV '%s' (backup: '%s')", path, backup_path)
    return empty_df, backup_path


def read_csv_safe(
    filepath: str | Path,
    columns: Sequence[str],
    dtypes: Mapping[str, Any] | None = None,
    *,
    auto_create: bool = True,
    recover_corrupted: bool = False,
) -> pd.DataFrame:
    """Read a CSV file into a schema- and dtype-validated pandas DataFrame.

    Args:
        filepath: Path to the CSV file.
        columns: Required column names in order.
        dtypes: Optional mapping of column name to pandas dtype.
        auto_create: Create the CSV with headers if missing.
        recover_corrupted: Back up and reset corrupted CSVs instead of raising.

    Returns:
        Validated DataFrame containing ``columns``.

    Raises:
        DataStorageError: If the file is missing (with ``auto_create=False``) or
            corrupted (with ``recover_corrupted=False``).
    """
    path = Path(filepath)
    col_list = list(columns)

    if not path.exists():
        if auto_create:
            ensure_csv_exists(path, col_list)
            return _empty_dataframe(col_list, dtypes=dtypes)
        raise DataStorageError(f"Required CSV file does not exist: '{path}'.")

    def _handle_corruption(message: str, cause: Exception | None = None) -> pd.DataFrame:
        logger.error(message)
        if recover_corrupted:
            recovered_df, _ = recover_corrupted_csv(path, col_list, dtypes=dtypes)
            return recovered_df
        raise DataStorageError(message) from cause

    try:
        # keep_default_na=False keeps empty text fields (e.g. remarks) as "" and preserves leading zeros.
        df = pd.read_csv(path, dtype="string", keep_default_na=False)
    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError,
        OSError,
        ValueError,
    ) as exc:
        return _handle_corruption(f"Corrupted or unreadable CSV file '{path}': {exc}", exc)

    # Extra unquoted commas on data rows cause pandas to shift leading fields into an Index or MultiIndex.
    if not isinstance(df.index, pd.RangeIndex):
        return _handle_corruption(
            f"Corrupted CSV file '{path}': row field count exceeds header column count."
        )

    missing_cols = [col for col in col_list if col not in df.columns]
    if missing_cols:
        return _handle_corruption(f"CSV file '{path}' is missing required columns: {missing_cols}")

    df = df[col_list].copy()
    if df.empty:
        return _empty_dataframe(col_list, dtypes=dtypes)

    if dtypes:
        for col in col_list:
            target_dtype = dtypes.get(col)
            if target_dtype is None:
                continue
            try:
                if target_dtype in ("Int64", "int64", int):
                    df[col] = _parse_numeric_column(df[col], col, integer_only=True).astype(target_dtype)
                elif target_dtype in ("float64", "Float64", float):
                    df[col] = _parse_numeric_column(df[col], col, integer_only=False).astype(target_dtype)
                else:
                    df[col] = df[col].astype(target_dtype)
            except (ValueError, TypeError) as exc:
                return _handle_corruption(
                    f"Corrupted data type in '{path}' column '{col}': {exc}", exc
                )

    return df


def write_csv_safe(
    filepath: str | Path,
    df: pd.DataFrame,
    columns: Sequence[str],
) -> Path:
    """Atomically write ``df`` to ``filepath`` using the specified column order.

    Raises:
        DataStorageError: If ``df`` is not a DataFrame, lacks columns, or cannot be written.
    """
    if not isinstance(df, pd.DataFrame):
        raise DataStorageError("Expected a pandas DataFrame for CSV writing.")

    col_list = list(columns)
    missing_cols = [col for col in col_list if col not in df.columns]
    if missing_cols:
        raise DataStorageError(
            f"Cannot write CSV '{filepath}': DataFrame missing columns {missing_cols}."
        )

    path = Path(filepath)
    ordered = df[col_list]
    _atomic_write_text(path, ordered.to_csv(index=False))
    return path


def update_csv_safely(
    filepath: str | Path,
    columns: Sequence[str],
    updater: Callable[[pd.DataFrame], pd.DataFrame],
    dtypes: Mapping[str, Any] | None = None,
) -> pd.DataFrame:
    """Read a CSV, apply ``updater`` to a copy, and atomically persist the result.

    If ``updater`` raises an error, the original CSV file remains unchanged.
    """
    current_df = read_csv_safe(filepath, columns, dtypes=dtypes, auto_create=True)
    updated_df = updater(current_df.copy())
    if not isinstance(updated_df, pd.DataFrame):
        raise DataStorageError("CSV updater callback must return a pandas DataFrame.")
    write_csv_safe(filepath, updated_df, columns)
    return updated_df


def _core_csv_specs() -> tuple[tuple[str, tuple[str, ...], Mapping[str, str]], ...]:
    return (
        (config.STUDENTS_FILENAME, config.STUDENT_COLUMNS, config.STUDENT_DTYPES),
        (config.ATTENDANCE_FILENAME, config.ATTENDANCE_COLUMNS, config.ATTENDANCE_DTYPES),
        (config.MARKS_FILENAME, config.MARKS_COLUMNS, config.MARKS_DTYPES),
    )


def initialize_data_files(data_dir: str | Path | None = None) -> dict[str, Path]:
    """Ensure core runtime CSV files exist with headers without overwriting existing files."""
    created: dict[str, Path] = {}
    for filename, columns, _ in _core_csv_specs():
        target = config.get_data_path(filename, data_dir=data_dir)
        created[filename] = ensure_csv_exists(target, columns)
    return created


def load_sample_data(
    data_dir: str | Path | None = None,
    *,
    sample_dir: str | Path | None = None,
    overwrite: bool = False,
) -> dict[str, Path]:
    """Copy validated synthetic datasets from ``sample_data/`` into ``data_dir``.

    By default (``overwrite=False``), existing user data is never overwritten:
    if any target CSV already contains records, no files are modified and an
    empty dictionary is returned. Empty header-only runtime CSVs are safely
    populated with the sample datasets.

    Args:
        data_dir: Destination runtime data directory (defaults to ``DEFAULT_DATA_DIR``).
        sample_dir: Source sample data directory (defaults to ``SAMPLE_DATA_DIR``).
        overwrite: Set ``True`` to explicitly replace existing runtime records.

    Returns:
        Mapping of populated CSV filenames to their destination paths, or ``{}``
        if skipped because existing user data was detected.

    Raises:
        DataStorageError: If sample files are missing/corrupted, if ``data_dir``
            points to ``sample_dir``, or if an existing target file is corrupted.
    """
    src_dir = Path(sample_dir) if sample_dir is not None else config.SAMPLE_DATA_DIR
    target_dir = Path(data_dir) if data_dir is not None else config.DEFAULT_DATA_DIR

    if target_dir.resolve() == src_dir.resolve():
        raise DataStorageError("Destination data directory cannot be the same as sample_dir.")

    specs = _core_csv_specs()
    # Validate all sample CSVs before modifying any target file.
    sample_frames: list[tuple[str, tuple[str, ...], pd.DataFrame, Path]] = []
    for filename, columns, dtypes in specs:
        src_path = config.get_data_path(filename, data_dir=src_dir)
        df = read_csv_safe(
            src_path,
            columns,
            dtypes=dtypes,
            auto_create=False,
            recover_corrupted=False,
        )
        dst_path = config.get_data_path(filename, data_dir=target_dir)
        sample_frames.append((filename, columns, df, dst_path))

    if not overwrite:
        for filename, columns, dtypes in specs:
            dst_path = config.get_data_path(filename, data_dir=target_dir)
            if dst_path.exists():
                existing_df = read_csv_safe(
                    dst_path,
                    columns,
                    dtypes=dtypes,
                    auto_create=False,
                    recover_corrupted=False,
                )
                if not existing_df.empty:
                    logger.info(
                        "Skipping sample data copy: existing user data found in '%s'",
                        dst_path,
                    )
                    return {}

    copied: dict[str, Path] = {}
    for filename, columns, df, dst_path in sample_frames:
        write_csv_safe(dst_path, df, columns)
        copied[filename] = dst_path

    logger.info("Loaded synthetic sample datasets from '%s' into '%s'", src_dir, target_dir)
    return copied
