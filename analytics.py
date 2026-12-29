"""Print summary statistics for your expenses:  python analytics.py"""
from expense_tracker import eda
from expense_tracker.manager import ExpenseManager
from expense_tracker.utils import JSON_PATH


def main():
    manager = ExpenseManager()
    manager.migrate_once(JSON_PATH)
    frame = manager.all()
    if frame.empty:
        print("No expenses to analyse.")
        return
    print(frame.head(2), frame.tail(2), sep="\n")
    print(f"Rows: {frame.shape[0]}  Columns: {frame.shape[1]}")
    for name, value in eda.describe(frame).items():
        print(f"{name}: {value:,.2f}")
    print(eda.category_distribution(frame).to_string(index=False))
    print(frame.dtypes)


if __name__ == "__main__":
    main()
