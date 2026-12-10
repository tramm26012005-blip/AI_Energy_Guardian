"""Security helpers for CSV export sanitization."""

from __future__ import annotations

import pandas as pd

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _neutralize_cell(value):
    if isinstance(value, str) and value:
        stripped = value.lstrip(" ")
        if value[0] in FORMULA_PREFIXES or (stripped and stripped[0] in ("=", "+", "-", "@")):
            return "'" + value
    return value


def sanitize_csv_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Escape spreadsheet formula prefixes in non-numeric columns before CSV export."""
    cleaned = frame.copy()
    for column in cleaned.columns:
        dtype = cleaned[column].dtype
        if pd.api.types.is_numeric_dtype(dtype) or pd.api.types.is_datetime64_any_dtype(dtype):
            continue
        cleaned[column] = cleaned[column].map(_neutralize_cell)
    return cleaned
