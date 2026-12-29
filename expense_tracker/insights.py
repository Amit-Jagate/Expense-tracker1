"""Plain-English insights calculated from the data."""
from datetime import date

import pandas as pd

from . import eda


def generate(frame, budget_status=None, predicted=None, anomalies=None, today=None) -> list:
    if frame.empty:
        return ["No expenses yet. Add or import some to see insights."]
    today = pd.Timestamp(today or date.today())
    messages = []
    periods = frame["date"].dt.to_period("M")
    current = today.to_period("M")
    if (periods == current).any():
        # Compare the same number of days, so a half month is not compared with a full one
        previous = frame[(periods == current - 1) & (frame["date"].dt.day <= today.day)]
        latest = frame[(periods == current) & (frame["date"] <= today)]
        label = "so far this month compared with the same days last month"
    else:
        month = periods.max()
        latest, previous = frame[periods == month], frame[periods == month - 1]
        label = f"in {month.strftime('%B %Y')} compared with the month before"
    now = latest.groupby("category")["amount"].sum()
    before = previous.groupby("category")["amount"].sum()
    for category in now.sort_values(ascending=False).head(3).index:
        if before.get(category, 0) > 0:
            change = (now[category] / before[category] - 1) * 100
            if abs(change) >= 5:
                word = "increased" if change > 0 else "decreased"
                messages.append(f"Your {category} expenses {word} by {abs(change):.0f}% {label}.")
    top = eda.category_distribution(frame).iloc[0]
    messages.append(f"{top['category'].title()} is your highest spending category "
                    f"({top['percent']:.0f}% of the selected spending).")
    overall_limit = None
    if budget_status is not None:
        for row in budget_status.itertuples():
            name = "monthly" if row.category == "overall" else f"{row.category} monthly"
            if row.category == "overall":
                overall_limit = row.budget
            if row.category == "overall" or row.used_pct >= 80:
                messages.append(f"You have used {row.used_pct:.0f}% of your {name} budget.")
    if predicted is not None and overall_limit and predicted > overall_limit:
        messages.append(f"Predicted spending ({predicted:,.0f}) may exceed your monthly budget "
                        f"({overall_limit:,.0f}).")
    if anomalies is not None and len(anomalies):
        messages.append(f"{len(anomalies)} unusually high transaction(s) detected. "
                        "Review them on the Anomaly Detection page.")
    return messages
