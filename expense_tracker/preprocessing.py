"""Data cleaning with Pandas and NumPy: missing values, duplicates, types, categories."""
import numpy as np
import pandas as pd

from .utils import ValidationError, normalize_category

FIELDS = ["date", "amount", "category", "description", "payment_method"]


def missing_report(raw: pd.DataFrame) -> pd.DataFrame:
    blank = raw.replace(r"^\s*$", np.nan, regex=True)
    counts = blank.isna().sum()
    return pd.DataFrame({"column": counts.index, "missing": counts.values,
                         "percent": (counts.values / max(len(raw), 1) * 100).round(2)})


def find_duplicates(frame: pd.DataFrame) -> pd.DataFrame:
    """Rows that match on every field except the ID. They may be real repeat purchases."""
    columns = [c for c in FIELDS if c in frame.columns]
    return frame[frame.duplicated(columns, keep=False)]


def _category(value):
    try:
        return normalize_category(value)
    except ValidationError:
        return "uncategorized"


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Convert types, standardise categories and drop rows without a usable date or amount."""
    frame = raw.copy()
    for column in FIELDS:
        if column not in frame:
            frame[column] = np.nan
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce", format="%Y-%m-%d")
    frame["amount"] = pd.to_numeric(frame["amount"], errors="coerce")
    frame = frame[frame["date"].notna() & np.isfinite(frame["amount"]) & (frame["amount"] > 0)].copy()
    frame["category"] = frame["category"].map(_category)
    for column in ("description", "payment_method"):
        frame[column] = frame[column].fillna("").astype(str).str.strip()
    return frame.sort_values("date").reset_index(drop=True)
