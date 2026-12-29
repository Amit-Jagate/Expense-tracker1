"""Command-line menu. It keeps every option of the original program."""
from expense_tracker import eda
from expense_tracker.manager import ExpenseManager
from expense_tracker.utils import DB_PATH, JSON_PATH, ValidationError

MENU = """
Welcome to Expense Analytics
1. Add expense        2. View expenses      3. Total expense
4. Category expense   5. Category summary   6. Export to CSV
7. Monthly expense    8. Delete expense     9. Update expense
10. Exit
"""


class ExpenseApp:
    def __init__(self, manager):
        self.manager = manager
        self.actions = {"1": self.add, "2": self.view, "3": self.total, "4": self.category_total,
                        "5": self.category_summary, "6": self.export, "7": self.monthly,
                        "8": self.delete, "9": self.update}

    def run(self):
        while True:
            choice = input(MENU + "Choose: ").strip()
            if choice == "10":
                break
            action = self.actions.get(choice)
            if not action:
                print("Invalid option. Please try again.")
                continue
            try:
                action()
            except ValidationError as error:
                print(error)
        print("Thank you for using Expense Analytics")

    def add(self):
        new_id = self.manager.add(input("Amount: "), input("Date (YYYY-MM-DD): "),
                                  input("Category: "), input("Description: "))
        print(f"Expense #{new_id} saved.")

    def view(self):
        frame = self.manager.all()
        if frame.empty:
            print("No expenses yet.")
        else:
            print(frame.assign(date=frame["date"].dt.date).to_string(index=False))

    def total(self):
        print(f"Total expense: {self.manager.all()['amount'].sum():,.2f}")

    def category_total(self):
        name = input("Category: ")
        print(f"Total for {name}: {self.manager.search(categories=[name])['amount'].sum():,.2f}")

    def category_summary(self):
        print(eda.category_distribution(self.manager.all()).to_string(index=False))

    def export(self):
        path = DB_PATH.parent / "expenses_export.csv"
        path.write_bytes(self.manager.to_csv())
        print(f"Saved to {path}")

    def monthly(self):
        print(eda.period_totals(self.manager.all(), "MS").to_string(index=False))

    def delete(self):
        self.view()
        expense_id = input("ID to delete: ")
        row = self.manager.get(expense_id)
        if input(f"Delete #{row['id']} ({row['category']}, {row['amount']})? y/n: ").lower() == "y":
            self.manager.delete(row["id"])
            print("Expense deleted.")

    def update(self):
        self.view()
        row = self.manager.get(input("ID to update: "))
        changes = {}
        for field in ("amount", "date", "category", "description"):
            value = input(f"New {field} (Enter keeps {row[field]}): ")
            if value.strip():
                changes[field] = value
        self.manager.update(row["id"], **changes)
        print("Expense updated.")


if __name__ == "__main__":
    manager = ExpenseManager()
    try:
        added, errors = manager.migrate_once(JSON_PATH)
        if added:
            print(f"Migrated {added} expense(s) from expense.json.")
        for message in errors:
            print(message)
    except ValidationError as error:
        print(error)
    try:
        ExpenseApp(manager).run()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye. Your changes are already saved.")
