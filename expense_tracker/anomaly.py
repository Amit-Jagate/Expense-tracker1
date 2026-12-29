"""Unusual expense detection. A flag means 'please check', never 'fraud'."""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

MIN_RECORDS = 10


def detect(frame: pd.DataFrame, threshold: float = 3.5) -> pd.DataFrame:
    """Modified z-score (median and MAD) on log amounts, compared within each category.

    Isolation Forest is shown as a second opinion when there are 50 or more records.
    Returns only the flagged rows, with a score and a reason.
    """
    columns = list(frame.columns) + ["score", "reason", "isolation_forest"]
    if len(frame) < MIN_RECORDS:
        return pd.DataFrame(columns=columns)
    data = frame.copy()
    logs = np.log(data["amount"])
    data["score"], data["reason"] = 0.0, ""
    for category, group in data.groupby("category"):
        use_own = len(group) >= MIN_RECORDS
        reference = group.index if use_own else data.index
        median = logs.loc[reference].median()
        mad = (logs.loc[reference] - median).abs().median()
        if mad == 0:
            mad = 0.1  # all similar amounts: avoid dividing by zero
        data.loc[group.index, "score"] = 0.6745 * (logs.loc[group.index] - median) / mad
        typical = data.loc[reference, "amount"].median()
        label = f"'{category}'" if use_own else "all your"
        for index, amount in group["amount"].items():
            data.loc[index, "reason"] = (f"{amount / typical:.1f} times the typical "
                                         f"{label} expense of {typical:,.0f}")
    data["isolation_forest"] = "not run"
    if len(data) >= 50:
        features = np.column_stack([logs, data["date"].dt.dayofweek, data["score"]])
        model = IsolationForest(contamination=0.03, random_state=42).fit(features)
        data["isolation_forest"] = np.where(model.predict(features) == -1, "also unusual", "normal")
    flagged = data[(data["score"] > threshold) & (data["amount"] > 0)]
    return flagged.sort_values("score", ascending=False)[columns].round({"score": 2})


def suspicious_patterns(frame: pd.DataFrame) -> list:
    if frame.empty:
        return []
    messages = []
    keys = ["date", "amount", "category"]
    repeats = frame[frame.duplicated(keys, keep=False)].groupby(keys).size()
    for (day, amount, category), count in repeats.tail(10).items():
        messages.append(f"{day:%d %b %Y}: {count} identical '{category}' entries of {amount:,.0f}. "
                        "Check for double entry.")
    per_day = frame.groupby("date").size()
    for day, count in per_day[per_day >= 6].tail(5).items():
        messages.append(f"{day:%d %b %Y}: {count} transactions in one day.")
    return messages
