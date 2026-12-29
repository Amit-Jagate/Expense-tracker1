"""Streamlit dashboard. Run with:  streamlit run app.py"""
from datetime import date

import pandas as pd
import streamlit as st

from expense_tracker import anomaly, eda, forecasting, insights, preprocessing
from expense_tracker import visualization as viz
from expense_tracker.manager import OVERALL, ExpenseManager
from expense_tracker.utils import (DB_PATH, DEMO_DB_PATH, JSON_PATH, MODEL_DIR, SAMPLE_CSV,
                                   ValidationError)


def money(value):
    return f"₹{value:,.0f}"


def get_manager(demo):
    if demo:
        manager = ExpenseManager(DEMO_DB_PATH)
        if manager.all().empty:
            manager.import_csv(SAMPLE_CSV, skip_existing=False)
    else:
        manager = ExpenseManager(DB_PATH)
        manager.migrate_once(JSON_PATH)
    return manager


def get_forecast(data, demo):
    """Return (result, future, error_message). Uses all data, not the sidebar filters."""
    try:
        series = forecasting.monthly_series(data)
        path = MODEL_DIR / ("forecast_demo.joblib" if demo else "forecast.joblib")
        result = forecasting.load_or_train(series, path)
        return result, forecasting.forecast(result), None
    except forecasting.InsufficientDataError as error:
        return None, None, str(error)


def next_month_value(future):
    if future is None:
        return None
    target = pd.Timestamp(date.today()).to_period("M") + 1
    match = future[future["date"].dt.to_period("M") == target]
    return None if match.empty else float(match["predicted"].iloc[0])


def sidebar_filters(manager, data):
    if data.empty:
        return data
    st.sidebar.subheader("Filters")
    low, high = data["date"].min().date(), data["date"].max().date()
    chosen = st.sidebar.date_input("Date range", (low, high), min_value=low, max_value=high)
    start, end = chosen if len(chosen) == 2 else (low, high)
    categories = st.sidebar.multiselect("Categories", sorted(data["category"].unique()))
    smallest, largest = float(data["amount"].min()), float(data["amount"].max())
    minimum = st.sidebar.number_input("Minimum amount", min_value=0.0, value=0.0)
    maximum = st.sidebar.number_input("Maximum amount (0 = no limit)", min_value=0.0, value=0.0,
                                      help=f"Your amounts range from {smallest:,.0f} to {largest:,.0f}")
    return manager.search(start, end, categories, minimum or None, maximum or None)


def overview(manager, data, view, demo):
    result, future, error = get_forecast(data, demo)
    predicted = next_month_value(future)
    status = manager.budget_status()
    today = pd.Timestamp(date.today())
    current = data[data["date"].dt.to_period("M") == today.to_period("M")]
    overall = status[status["category"] == "overall"]
    cards = [
        ("💰 Total expenses", money(view["amount"].sum())),
        ("📅 Current month", money(current["amount"].sum())),
        ("📊 Average daily", money(eda.average_daily(view))),
        ("🔺 Highest expense", money(eda.describe(view)["max"])),
        ("🎯 Remaining budget", "Not set" if overall.empty else money(overall["remaining"].iloc[0])),
        ("🔮 Predicted next month", "Not available" if predicted is None else money(predicted)),
    ]
    columns = st.columns(3)
    for number, (label, value) in enumerate(cards):
        columns[number % 3].metric(label, value)
    st.caption("Current month, budget and prediction use all data. The other cards follow the filters.")
    if error:
        st.info(error)
    st.subheader("Insights")
    for message in insights.generate(data, status, predicted, anomaly.detect(data)):
        st.markdown(f"- {message}")
    if not view.empty:
        left, right = st.columns(2)
        left.plotly_chart(viz.monthly_trend(view))
        right.plotly_chart(viz.donut(view))


def management(manager, data, view, demo):
    add, edit, data_tab = st.tabs(["Add", "View, update, delete", "Import and migrate"])
    with add, st.form("add", clear_on_submit=True):
        amount = st.text_input("Amount")
        day = st.date_input("Date", date.today(), max_value=date.today())
        category = st.selectbox("Category", manager.categories())
        custom = st.text_input("Or type a new category")
        description = st.text_input("Description")
        method = st.selectbox("Payment method", ["upi", "card", "cash", "net banking", ""])
        if st.form_submit_button("Add expense"):
            new_id = manager.add(amount, day, custom.strip() or category, description, method)
            st.success(f"Saved expense #{new_id}.")
    with edit:
        text = st.text_input("Search description")
        shown = view[view["description"].str.contains(text, case=False, regex=False)] if text else view
        st.dataframe(shown, hide_index=True)
        chosen = st.number_input("Expense ID to edit", min_value=1, step=1)
        try:
            row = manager.get(int(chosen))
        except ValidationError as error:
            st.info(str(error))
        else:
            with st.form(f"edit{row['id']}"):
                changes = {k: st.text_input(k.replace("_", " ").title(), str(row[k]))
                           for k in ("date", "amount", "category", "description", "payment_method")}
                if st.form_submit_button("Save changes"):
                    manager.update(row["id"], **changes)
                    st.success("Updated. The table refreshes on your next action.")
            sure = st.checkbox(f"Yes, delete expense #{row['id']}", key=f"sure{row['id']}")
            if st.button("Delete", disabled=not sure):
                manager.delete(row["id"])
                st.success("Deleted. The table refreshes on your next action.")
    with data_tab:
        upload = st.file_uploader("CSV with columns: date, amount, category, description, "
                                  "payment_method", type="csv")
        skip = st.checkbox("Skip records that already exist", value=True)
        if upload and st.button("Import CSV"):
            added, errors = manager.import_csv(upload, skip)
            st.success(f"Imported {added} record(s).")
            if errors:
                st.warning(f"Rejected {len(errors)} record(s):\n\n" + "\n\n".join(errors[:20]))
        if not demo and st.button("Migrate data/expense.json"):
            added, errors = manager.migrate_json(JSON_PATH)
            st.success(f"Added {added} new record(s); {len(errors)} rejected.")


def analytics_page(manager, data, view, demo):
    if view.empty:
        st.info("No expenses match the filters.")
        return
    st.dataframe(pd.DataFrame([eda.describe(view)]).round(2), hide_index=True)
    for chart in (viz.category_bar, viz.category_comparison, viz.heatmap):
        st.plotly_chart(chart(view))
    label = st.selectbox("Period", ["Daily", "Weekly", "Monthly", "Yearly"], index=2)
    freq = {"Daily": "D", "Weekly": "W", "Monthly": "MS", "Yearly": "YS"}[label]
    st.dataframe(eda.period_totals(view, freq), hide_index=True)
    highest, lowest = eda.extremes(view, freq)
    st.write(f"Highest: {highest['date']:%d %b %Y} ({money(highest['amount'])}). "
             f"Lowest: {lowest['date']:%d %b %Y} ({money(lowest['amount'])}).")
    st.subheader("Month-over-month growth")
    st.dataframe(eda.month_over_month(view), hide_index=True)
    st.subheader("Patterns")
    for message in eda.patterns(view):
        st.markdown(f"- {message}")
    st.subheader("Data quality")
    st.dataframe(preprocessing.missing_report(view), hide_index=True)
    duplicates = preprocessing.find_duplicates(view)
    st.write(f"{len(duplicates)} row(s) look like duplicates.")
    if not duplicates.empty:
        st.dataframe(duplicates, hide_index=True)


def budget_page(manager, data, view, demo):
    with st.form("budget"):
        options = [OVERALL] + manager.categories()
        category = st.selectbox("Monthly limit for", options,
                                format_func=lambda c: "All spending" if c == OVERALL else c)
        amount = st.number_input("Limit (0 removes it)", min_value=0.0, step=500.0)
        if st.form_submit_button("Save budget"):
            if amount:
                manager.set_budget(amount, category)
            else:
                manager.remove_budget(category)
    status = manager.budget_status()
    if status.empty:
        st.info("No budgets set yet.")
        return
    for row in status.itertuples():
        st.progress(min(row.used_pct / 100, 1.0), text=f"{row.category}: {row.used_pct:.0f}% used")
    st.dataframe(status, hide_index=True)
    st.plotly_chart(viz.budget_chart(status))


def forecast_page(manager, data, view, demo):
    result, future, error = get_forecast(data, demo)
    if error:
        st.warning(error)
        return
    st.write(f"Selected model: **{result['name']}** (lowest error on validation folds)")
    st.plotly_chart(viz.forecast_chart(result["series"], result["test"], future))
    st.dataframe(future, hide_index=True)
    st.subheader("Model comparison (lower MAE and RMSE are better)")
    st.dataframe(result["scores"].round(2), hide_index=True)
    scores = result["scores"].set_index("model")
    if scores.loc[result["name"], "test_R2"] < 0:
        st.warning("R² is below 0: on the test months this model explains the variation worse "
                   "than a flat average. Treat the forecast as a rough guide.")
    st.caption("Forecasts use monthly totals only. They cannot predict one-off events, income "
               "changes or price shocks. Months with no records count as zero spending.")


def anomaly_page(manager, data, view, demo):
    flagged = anomaly.detect(data)
    flagged = flagged[flagged["id"].isin(view["id"])].copy()
    st.caption("A flag means the amount is unusual for you. It is not proof of fraud.")
    if len(data) < anomaly.MIN_RECORDS:
        st.info(f"At least {anomaly.MIN_RECORDS} expenses are needed.")
        return
    if not view.empty:
        st.plotly_chart(viz.anomaly_chart(view, flagged))
    reviews = manager.reviews()
    flagged["review"] = flagged["id"].map(reviews).fillna("not reviewed")
    st.dataframe(flagged, hide_index=True)
    if not flagged.empty:
        chosen = st.selectbox("Review expense ID", flagged["id"])
        status = st.radio("Result", ["expected", "needs checking"], horizontal=True)
        if st.button("Save review"):
            manager.set_review(int(chosen), status)
            st.success("Review saved.")
    st.subheader("Spending patterns to check")
    for message in anomaly.suspicious_patterns(view) or ["Nothing found."]:
        st.markdown(f"- {message}")


def reports(manager, data, view, demo):
    st.write(f"{len(view)} expense(s) match the filters.")
    prefix = "SYNTHETIC_" if demo else ""
    st.download_button("Download CSV", manager.to_csv(view), f"{prefix}expenses.csv", "text/csv")
    st.download_button("Download Excel report", manager.to_excel(view), f"{prefix}expense_report.xlsx")
    st.caption("The Budgets sheet always shows the current month for all data.")


PAGES = {"🏠 Overview": overview, "🧾 Expense Management": management,
         "📊 Spending Analytics": analytics_page, "🎯 Budget Management": budget_page,
         "🔮 Spending Forecast": forecast_page, "🔎 Anomaly Detection": anomaly_page,
         "📁 Reports": reports}


def main():
    st.set_page_config(page_title="Intelligent Expense Analytics", page_icon="💹", layout="wide")
    st.sidebar.title("Expense Analytics")
    page = st.sidebar.radio("Page", list(PAGES))
    demo = st.sidebar.toggle("Use synthetic demo data")
    st.title(page)
    if demo:
        st.warning("SYNTHETIC DEMO DATA. These are not real financial records.")
    try:
        manager = get_manager(demo)
        data = manager.all()
        view = sidebar_filters(manager, data)
        PAGES[page](manager, data, view, demo)
    except ValidationError as error:
        st.error(str(error))


if __name__ == "__main__":
    main()
