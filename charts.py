"""Matplotlib charts of your expenses:  python charts.py"""
import matplotlib.pyplot as plt

from expense_tracker import eda
from expense_tracker.manager import ExpenseManager
from expense_tracker.utils import JSON_PATH


def main():
    manager = ExpenseManager()
    manager.migrate_once(JSON_PATH)
    frame = manager.all()
    if frame.empty:
        print("No expenses to plot.")
        return
    categories = eda.category_distribution(frame).set_index("category")["amount"]
    months = frame.groupby(frame["date"].dt.to_period("M"))["amount"].sum()
    _, (bar, line, pie) = plt.subplots(1, 3, figsize=(15, 4))
    categories.plot(kind="bar", ax=bar, title="Expense by category")
    months.plot(kind="line", marker="o", ax=line, title="Monthly trend")
    categories.plot(kind="pie", autopct="%1.1f%%", ax=pie, title="Distribution", ylabel="")
    large = frame[frame["amount"] > 100]
    print(f"Expenses above 100:\n{large.to_string(index=False)}")
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
