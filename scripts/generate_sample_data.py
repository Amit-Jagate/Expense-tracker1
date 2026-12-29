"""Create SYNTHETIC demo data. These are not real financial records."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from expense_tracker.utils import SAMPLE_CSV  # noqa: E402

# category: (weight, typical amount, spread, descriptions)
PROFILE = {
    "food": (.34, 220, .5, ["lunch", "dosa", "dinner out", "coffee"]),
    "groceries": (.17, 650, .45, ["vegetables", "supermarket", "milk and eggs"]),
    "travelling": (.18, 180, .6, ["metro", "cab", "bus ticket", "fuel"]),
    "shopping": (.11, 1100, .55, ["clothes", "accessories", "home items"]),
    "entertainment": (.08, 450, .5, ["movie", "streaming", "games"]),
    "bills": (.06, 900, .3, ["electricity", "mobile recharge", "internet"]),
    "health": (.03, 600, .6, ["medicine", "clinic visit"]),
    "education": (.03, 800, .6, ["books", "online course"]),
}


def generate(rows=1000, start="2024-01-01", end="2026-12-28", seed=42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    days = pd.date_range(start, end)
    rent_days = days[days.day == 1]
    picked = days[np.sort(rng.integers(0, len(days), rows - len(rent_days)))]
    names = list(PROFILE)
    weights = np.array([PROFILE[n][0] for n in names])
    records = []
    for day in picked:
        category = rng.choice(names, p=weights / weights.sum())
        _, typical, spread, descriptions = PROFILE[category]
        season = 1.0
        if day.month in (10, 11) and category in ("shopping", "food", "entertainment"):
            season = 1.4  # festival season
        if day.month in (5, 12) and category == "travelling":
            season = 1.5  # holidays
        growth = 1 + 0.06 * (day.year - days[0].year)
        amount = typical * season * growth * rng.lognormal(0, spread)
        if rng.random() < 0.012:
            amount *= rng.uniform(5, 9)  # occasional unusual purchase
        records.append((day, round(float(amount), 2), category, rng.choice(descriptions)))
    for day in rent_days:
        records.append((day, 8000.0 + 500 * (day.year - days[0].year), "rent", "monthly rent"))
    frame = pd.DataFrame(records, columns=["date", "amount", "category", "description"])
    frame = frame.sort_values("date").reset_index(drop=True)
    frame["payment_method"] = rng.choice(["upi", "card", "cash", "net banking"], len(frame),
                                         p=[.55, .22, .18, .05])
    frame["date"] = frame["date"].dt.strftime("%Y-%m-%d")
    frame.insert(0, "transaction_id", [f"SYN{i:05d}" for i in range(1, len(frame) + 1)])
    return frame


if __name__ == "__main__":
    SAMPLE_CSV.parent.mkdir(parents=True, exist_ok=True)
    generate().to_csv(SAMPLE_CSV, index=False)
    print(f"Wrote synthetic data to {SAMPLE_CSV}")
