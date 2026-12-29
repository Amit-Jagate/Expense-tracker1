import json

import pandas as pd
import pytest

from expense_tracker import eda, preprocessing
from expense_tracker.manager import ExpenseManager
from expense_tracker.utils import ValidationError


@pytest.fixture
def manager(tmp_path):
    return ExpenseManager(tmp_path / "test.db")


def test_add_update_delete(manager):
    new_id = manager.add(100, "2026-01-05", "  FOOD ", "tea")
    assert manager.get(new_id)["category"] == "food"
    manager.update(new_id, amount="150")
    assert manager.get(new_id)["amount"] == 150
    manager.delete(new_id)
    assert manager.all().empty


@pytest.mark.parametrize("amount,day", [(-1, "2026-01-01"), (0, "2026-01-01"), ("abc", "2026-01-01"),
                                        ("nan", "2026-01-01"), (10, "2026-02-30"), (10, "2999-01-01")])
def test_invalid_input(manager, amount, day):
    with pytest.raises(ValidationError):
        manager.add(amount, day, "food")


@pytest.mark.parametrize("bad_id", [0, -1, 99, "abc"])
def test_invalid_id(manager, bad_id):
    manager.add(10, "2026-01-01", "food")
    with pytest.raises(ValidationError):
        manager.delete(bad_id)
    with pytest.raises(ValidationError):
        manager.update(bad_id, amount=5)
    assert len(manager.all()) == 1


def test_data_persists(tmp_path):
    ExpenseManager(tmp_path / "a.db").add(10, "2026-01-01", "pets")
    again = ExpenseManager(tmp_path / "a.db")
    assert len(again.all()) == 1 and "pets" in again.categories()


def test_search(manager):
    manager.add(10, "2026-01-01", "food")
    manager.add(500, "2026-02-01", "bills")
    assert len(manager.search(min_amount=100)) == 1
    assert len(manager.search(end="2026-01-31", categories=["Food"])) == 1


def test_migration_is_repeatable_and_keeps_json(manager, tmp_path):
    source = tmp_path / "e.json"
    row = {"amount": 200, "date": "2026-03-15", "category": "Food", "description": "dosa"}
    source.write_text(json.dumps([row, row, {"amount": -5}]))
    before = source.read_text()
    added, errors = manager.migrate_json(source)
    assert (added, len(errors)) == (2, 1)
    assert manager.migrate_json(source)[0] == 0
    assert source.read_text() == before


def test_damaged_json_and_csv(manager, tmp_path):
    (tmp_path / "bad.json").write_text("{oops")
    (tmp_path / "bad.csv").write_text("")
    with pytest.raises(ValidationError):
        manager.migrate_json(tmp_path / "bad.json")
    with pytest.raises(ValidationError):
        manager.import_csv(tmp_path / "bad.csv")


def test_csv_import_and_export(manager, tmp_path):
    source = tmp_path / "in.csv"
    source.write_text("Date,Amount,Category,Description\n2026-01-01,50,,=1+1\nbad,5,x,y\n")
    added, errors = manager.import_csv(source)
    assert (added, len(errors)) == (1, 1)
    assert manager.all().iloc[0]["category"] == "uncategorized"
    assert b"'=1+1" in manager.to_csv()
    assert manager.to_excel()[:2] == b"PK"


def test_budget(manager):
    manager.add(850, "2026-03-02", "food")
    manager.set_budget(1000)
    manager.set_budget(2000, "food")
    status = manager.budget_status(today="2026-03-20").set_index("category")
    assert status.loc["overall", "used_pct"] == 85
    assert status.loc["food", "remaining"] == 1150


def test_cleaning_and_eda(manager):
    raw = pd.DataFrame({"date": ["2026-01-01", "2026-01-01", "x", "2026-03-01"],
                        "amount": ["10", "10", "5", "40"], "category": ["Food", "Food", "a", None]})
    cleaned = preprocessing.clean(raw)
    assert len(cleaned) == 3
    assert len(preprocessing.find_duplicates(cleaned)) == 2
    assert preprocessing.missing_report(raw).set_index("column").loc["category", "missing"] == 1
    assert list(eda.period_totals(cleaned, "MS")["amount"]) == [20, 0, 40]
    assert eda.describe(manager.all())["total"] == 0
    assert eda.average_daily(manager.all()) == 0
