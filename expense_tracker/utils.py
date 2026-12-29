"""Shared paths and input validation."""
import math
import re
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "expenses.db"
DEMO_DB_PATH = DATA_DIR / "demo.db"
JSON_PATH = DATA_DIR / "expense.json"
SAMPLE_CSV = DATA_DIR / "sample" / "synthetic_expenses.csv"
MODEL_DIR = ROOT / "models"

DEFAULT_CATEGORIES = [
    "food", "travelling", "shopping", "bills", "entertainment",
    "health", "education", "rent", "groceries", "uncategorized",
]
ALIASES = {"foods": "food", "traveling": "travelling", "bill": "bills", "grocery": "groceries"}
MAX_AMOUNT = 1_000_000_000


class ValidationError(ValueError):
    """Raised when user input is not valid."""


def is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return str(value).strip() == ""


def validate_amount(value) -> float:
    try:
        amount = float(str(value).replace(",", "").strip())
    except ValueError:
        raise ValidationError(f"Amount must be a number, got {value!r}.") from None
    if not math.isfinite(amount) or amount <= 0 or amount > MAX_AMOUNT:
        raise ValidationError(f"Amount must be greater than 0 and at most {MAX_AMOUNT:,}.")
    return round(amount, 2)


def validate_date(value) -> str:
    """Return the date as YYYY-MM-DD. Future dates are rejected."""
    if isinstance(value, datetime):
        parsed = value.date()
    elif isinstance(value, date):
        parsed = value
    else:
        try:
            parsed = datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
        except ValueError:
            raise ValidationError(f"Date must be a real date as YYYY-MM-DD, got {value!r}.") from None
    if parsed > date.today():
        raise ValidationError("Date cannot be in the future.")
    if parsed.year < 1900:
        raise ValidationError("Date must be in 1900 or later.")
    return parsed.isoformat()


def normalize_category(value) -> str:
    if is_blank(value):
        return "uncategorized"
    name = re.sub(r"\s+", " ", str(value).strip().lower())
    if len(name) > 40:
        raise ValidationError("Category name must be 40 characters or fewer.")
    return ALIASES.get(name, name)


def clean_text(value) -> str:
    return "" if is_blank(value) else str(value).strip()
