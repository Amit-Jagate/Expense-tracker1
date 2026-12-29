"""Exploratory data analysis. Every function accepts an empty DataFrame."""
import numpy as np
import pandas as pd

STAT_NAMES = ["count", "total", "mean", "median", "std", "min", "max"]


def describe(frame) -> dict:
    if frame.empty:
        return dict.fromkeys(STAT_NAMES, 0.0)
    a = frame["amount"].to_numpy(dtype=float)
    values = [len(a), a.sum(), a.mean(), np.median(a),
              a.std(ddof=1) if len(a) > 1 else 0.0, a.min(), a.max()]
    return {name: float(v) for name, v in zip(STAT_NAMES, values)}


def period_totals(frame, freq="MS") -> pd.DataFrame:
    """Totals per day ('D'), week ('W'), month ('MS') or year ('YS'). Gaps count as 0."""
    if frame.empty:
        return pd.DataFrame(columns=["date", "amount"])
    return frame.set_index("date")["amount"].resample(freq).sum().reset_index()


def category_distribution(frame) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=["category", "amount", "percent"])
    totals = frame.groupby("category")["amount"].sum().sort_values(ascending=False)
    return pd.DataFrame({"category": totals.index, "amount": totals.values,
                         "percent": (totals.values / totals.sum() * 100).round(1)})


def month_over_month(frame) -> pd.DataFrame:
    months = period_totals(frame, "MS")
    months["growth_pct"] = (months["amount"].pct_change() * 100).replace([np.inf, -np.inf], np.nan).round(1)
    return months


def average_daily(frame) -> float:
    """Total divided by calendar days from the first to the last expense."""
    if frame.empty:
        return 0.0
    days = (frame["date"].max() - frame["date"].min()).days + 1
    return float(frame["amount"].sum() / days)


def extremes(frame, freq="MS"):
    """(highest, lowest) period among periods that have spending."""
    totals = period_totals(frame, freq)
    totals = totals[totals["amount"] > 0]
    if totals.empty:
        return None, None
    return totals.loc[totals["amount"].idxmax()], totals.loc[totals["amount"].idxmin()]


def patterns(frame) -> list:
    if frame.empty:
        return []
    daily = period_totals(frame, "D")
    weekend = daily["date"].dt.dayofweek >= 5
    found = []
    if weekend.any() and (~weekend).any():
        found.append(f"Average spend per day: {daily.loc[weekend, 'amount'].mean():,.0f} on weekends, "
                     f"{daily.loc[~weekend, 'amount'].mean():,.0f} on weekdays.")
    by_day = daily.groupby(daily["date"].dt.day_name())["amount"].mean()
    found.append(f"{by_day.idxmax()} has the highest average daily spending.")
    found.append(f"'{frame['category'].mode().iloc[0]}' is your most frequent category.")
    methods = frame.loc[frame["payment_method"] != "", "payment_method"]
    if not methods.empty:
        found.append(f"'{methods.mode().iloc[0]}' is your most used payment method.")
    return found
