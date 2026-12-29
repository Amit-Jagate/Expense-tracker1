"""Business logic: expenses, categories, budgets, import, export and migration."""
import json
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date
from io import BytesIO
from pathlib import Path

import pandas as pd

from . import eda
from .database import Database
from .utils import (DB_PATH, DEFAULT_CATEGORIES, ValidationError, clean_text,
                    normalize_category, validate_amount, validate_date)

COLUMNS = ["id", "date", "amount", "category", "description", "payment_method"]
OVERALL = "*"
INSERT = ("INSERT INTO expenses (date, amount, category, description, payment_method) "
          "VALUES (:date, :amount, :category, :description, :payment_method)")


@dataclass
class Expense:
    """One validated expense."""
    amount: float
    date: str
    category: str
    description: str = ""
    payment_method: str = ""

    def __post_init__(self):
        self.amount = validate_amount(self.amount)
        self.date = validate_date(self.date)
        self.category = normalize_category(self.category)
        self.description = clean_text(self.description)
        self.payment_method = clean_text(self.payment_method).lower()


class ExpenseManager:
    def __init__(self, db_path=DB_PATH):
        self.db = Database(db_path)
        self.db.executemany("INSERT OR IGNORE INTO categories VALUES (?)",
                            [(c,) for c in DEFAULT_CATEGORIES])

    # ----- expenses (every change is saved immediately) -----
    def add(self, amount, date, category, description="", payment_method="") -> int:
        expense = Expense(amount, date, category, description, payment_method)
        self.add_category(expense.category)
        return self.db.execute(INSERT, asdict(expense))[0]

    def get(self, expense_id) -> dict:
        try:
            expense_id = int(str(expense_id).strip())
        except ValueError:
            raise ValidationError("Expense ID must be a whole number.") from None
        rows = self.db.query("SELECT * FROM expenses WHERE id = ?", (expense_id,))
        if not rows:
            raise ValidationError(f"No expense found with ID {expense_id}.")
        return rows[0]

    def update(self, expense_id, **changes):
        current = self.get(expense_id)
        unknown = set(changes) - set(COLUMNS[1:])
        if unknown:
            raise ValidationError(f"Unknown fields: {', '.join(sorted(unknown))}")
        merged = {k: current[k] for k in COLUMNS[1:]}
        merged.update(changes)
        expense = Expense(**merged)
        self.add_category(expense.category)
        self.db.execute(
            "UPDATE expenses SET date=:date, amount=:amount, category=:category, "
            "description=:description, payment_method=:payment_method WHERE id=:id",
            {**asdict(expense), "id": current["id"]})

    def delete(self, expense_id):
        self.db.execute("DELETE FROM expenses WHERE id = ?", (self.get(expense_id)["id"],))

    def all(self) -> pd.DataFrame:
        frame = pd.DataFrame(self.db.query("SELECT * FROM expenses ORDER BY date, id"),
                             columns=COLUMNS)
        frame["date"] = pd.to_datetime(frame["date"])
        frame["amount"] = frame["amount"].astype(float)
        return frame

    def search(self, start=None, end=None, categories=None, min_amount=None,
               max_amount=None, text=None) -> pd.DataFrame:
        frame = self.all()
        mask = pd.Series(True, index=frame.index)
        if start:
            mask &= frame["date"] >= pd.Timestamp(start)
        if end:
            mask &= frame["date"] <= pd.Timestamp(end)
        if categories:
            mask &= frame["category"].isin([normalize_category(c) for c in categories])
        if min_amount is not None:
            mask &= frame["amount"] >= min_amount
        if max_amount is not None:
            mask &= frame["amount"] <= max_amount
        if text:
            mask &= frame["description"].str.contains(text, case=False, regex=False)
        return frame[mask]

    # ----- categories and budgets -----
    def categories(self) -> list:
        return [r["name"] for r in self.db.query("SELECT name FROM categories ORDER BY name")]

    def add_category(self, name):
        self.db.execute("INSERT OR IGNORE INTO categories VALUES (?)", (normalize_category(name),))

    def set_budget(self, amount, category=OVERALL):
        """Set a monthly limit for one category, or for all spending (OVERALL)."""
        if category != OVERALL:
            category = normalize_category(category)
            self.add_category(category)
        self.db.execute("INSERT OR REPLACE INTO budgets VALUES (?, ?)",
                        (category, validate_amount(amount)))

    def remove_budget(self, category=OVERALL):
        self.db.execute("DELETE FROM budgets WHERE category = ?", (category,))

    def budgets(self) -> dict:
        return {r["category"]: r["amount"] for r in self.db.query("SELECT * FROM budgets")}

    def budget_status(self, today=None) -> pd.DataFrame:
        """Budget vs actual spending for the current month."""
        today = pd.Timestamp(today or date.today())
        frame = self.all()
        month = frame[frame["date"].dt.to_period("M") == today.to_period("M")]
        spent = month.groupby("category")["amount"].sum()
        rows = []
        for category, limit in sorted(self.budgets().items()):
            used = float(month["amount"].sum() if category == OVERALL else spent.get(category, 0))
            rows.append({"category": "overall" if category == OVERALL else category,
                         "budget": limit, "spent": used, "remaining": limit - used,
                         "used_pct": round(used / limit * 100, 1)})
        return pd.DataFrame(rows, columns=["category", "budget", "spent", "remaining", "used_pct"])

    # ----- anomaly reviews -----
    def set_review(self, expense_id, status):
        self.db.execute("INSERT OR REPLACE INTO reviews VALUES (?, ?)",
                        (self.get(expense_id)["id"], status))

    def reviews(self) -> dict:
        return {r["expense_id"]: r["status"] for r in self.db.query("SELECT * FROM reviews")}

    # ----- import, migration, export -----
    def _bulk_import(self, records, skip_existing):
        """Validate each record. Return (number_added, list_of_error_messages)."""
        key = lambda r: (r["date"], r["amount"], r["category"], r["description"], r["payment_method"])
        existing = Counter(key(r) for r in self.db.query("SELECT * FROM expenses"))
        valid, errors = [], []
        for number, record in enumerate(records, start=1):
            try:
                if not isinstance(record, dict):
                    raise ValidationError("Record is not an object.")
                row = asdict(Expense(record.get("amount"), record.get("date"),
                                     record.get("category"), record.get("description"),
                                     record.get("payment_method")))
            except ValidationError as error:
                errors.append(f"Record {number}: {error}")
                continue
            if skip_existing and existing[key(row)] > 0:
                existing[key(row)] -= 1
                continue
            valid.append(row)
        self.db.executemany("INSERT OR IGNORE INTO categories VALUES (?)",
                            [(r["category"],) for r in valid])
        self.db.executemany(INSERT, valid)
        return len(valid), errors

    def import_csv(self, source, skip_existing=True):
        try:
            frame = pd.read_csv(source, dtype=str, keep_default_na=False)
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, OSError) as error:
            raise ValidationError(f"Could not read the CSV file: {error}") from None
        frame.columns = [c.strip().lower().replace(" ", "_") for c in frame.columns]
        missing = {"date", "amount"} - set(frame.columns)
        if missing:
            raise ValidationError(f"CSV is missing columns: {', '.join(sorted(missing))}")
        return self._bulk_import(frame.to_dict("records"), skip_existing)

    def migrate_json(self, path):
        """Copy old JSON records into SQLite. The JSON file is never modified."""
        try:
            records = json.loads(Path(path).read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise ValidationError(f"File not found: {path}") from None
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValidationError(f"The JSON file is damaged: {error}") from None
        if not isinstance(records, list):
            raise ValidationError("The JSON file must contain a list of expenses.")
        return self._bulk_import(records, skip_existing=True)

    def migrate_once(self, path):
        """Migrate automatically on the first run only."""
        if self.db.query("SELECT 1 FROM meta WHERE key='migrated'") or not Path(path).exists():
            return 0, []
        result = self.migrate_json(path)
        self.db.execute("INSERT OR REPLACE INTO meta VALUES ('migrated', '1')")
        return result

    @staticmethod
    def _safe_export(frame) -> pd.DataFrame:
        """Format dates and stop spreadsheet apps from running text as formulas."""
        out = frame.copy()
        out["date"] = out["date"].dt.strftime("%Y-%m-%d")
        for column in ("category", "description", "payment_method"):
            out[column] = out[column].map(
                lambda v: "'" + v if v.startswith(("=", "+", "-", "@")) else v)
        return out

    def to_csv(self, frame=None) -> bytes:
        frame = self.all() if frame is None else frame
        return self._safe_export(frame).to_csv(index=False).encode("utf-8-sig")

    def to_excel(self, frame=None) -> bytes:
        frame = self.all() if frame is None else frame
        safe = self._safe_export(frame)
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            safe.to_excel(writer, sheet_name="Expenses", index=False)
            eda.category_distribution(frame).to_excel(writer, sheet_name="Categories", index=False)
            eda.period_totals(frame, "MS").to_excel(writer, sheet_name="Monthly", index=False)
            self.budget_status().to_excel(writer, sheet_name="Budgets", index=False)
        return buffer.getvalue()
