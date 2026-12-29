"""Plotly charts for the dashboard, with one consistent colour set."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from . import eda

COLORS = ["#2563eb", "#0d9488", "#d97706", "#7c3aed", "#dc2626", "#0891b2", "#65a30d", "#64748b"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _style(fig, title):
    fig.update_layout(title=title, template="plotly_white", colorway=COLORS,
                      margin=dict(l=10, r=10, t=50, b=10))
    return fig


def category_bar(frame):
    data = eda.category_distribution(frame)
    return _style(px.bar(data, x="category", y="amount"), "Spending by category")


def monthly_trend(frame):
    data = eda.period_totals(frame, "MS")
    return _style(px.line(data, x="date", y="amount", markers=True), "Monthly spending trend")


def donut(frame):
    data = eda.category_distribution(frame)
    fig = px.pie(data, names="category", values="amount", hole=0.55, color_discrete_sequence=COLORS)
    return _style(fig, "Expense distribution")


def heatmap(frame):
    """Weekday (rows) by week (columns), for the latest 53 weeks."""
    daily = eda.period_totals(frame, "D")
    daily = daily[daily["date"] > daily["date"].max() - pd.Timedelta(weeks=53)]
    daily = daily.assign(week=daily["date"].dt.to_period("W").dt.start_time,
                         day=daily["date"].dt.day_name())
    grid = daily.pivot_table(index="day", columns="week", values="amount").reindex(WEEKDAYS)
    fig = go.Figure(go.Heatmap(z=grid.values, x=grid.columns, y=grid.index, colorscale="Blues"))
    fig.update_yaxes(autorange="reversed")
    return _style(fig, "Daily spending heatmap")


def category_comparison(frame):
    data = frame.assign(month=frame["date"].dt.strftime("%Y-%m"))
    last = sorted(data["month"].unique())[-6:]
    data = data[data["month"].isin(last)].groupby(["month", "category"], as_index=False)["amount"].sum()
    fig = px.bar(data, x="month", y="amount", color="category", barmode="group",
                 color_discrete_sequence=COLORS)
    fig.update_xaxes(type="category")
    return _style(fig, "Category comparison (latest 6 months)")


def budget_chart(status):
    fig = go.Figure([go.Bar(name="Budget", x=status["category"], y=status["budget"]),
                     go.Bar(name="Actual", x=status["category"], y=status["spent"])])
    fig.update_layout(barmode="group")
    return _style(fig, "Budget vs actual (this month)")


def forecast_chart(series, test, future):
    fig = go.Figure([
        go.Scatter(x=series.index, y=series.values, name="Actual", mode="lines+markers"),
        go.Scatter(x=test["date"], y=test["predicted"], name="Predicted (test months)",
                   mode="lines+markers", line=dict(dash="dot")),
        go.Scatter(x=future["date"], y=future["predicted"], name="Forecast",
                   mode="lines+markers", line=dict(dash="dash")),
    ])
    return _style(fig, "Actual vs predicted monthly spending")


def anomaly_chart(frame, flagged):
    data = frame.assign(status=frame["id"].isin(flagged["id"]).map({True: "Flagged", False: "Normal"}))
    fig = px.scatter(data, x="date", y="amount", color="status",
                     hover_data=["id", "category", "description"],
                     color_discrete_map={"Normal": "#94a3b8", "Flagged": "#dc2626"})
    return _style(fig, "Unusual transactions")
