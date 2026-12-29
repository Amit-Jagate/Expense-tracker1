import numpy as np
import pandas as pd
import pytest

from expense_tracker import anomaly, forecasting, insights
from expense_tracker.manager import ExpenseManager


def make_series(months=30):
    index = pd.date_range("2023-01-01", periods=months, freq="MS")
    return pd.Series(1000 + 10 * np.arange(months) + 100 * np.sin(np.arange(months)), index=index)


def test_features_do_not_use_current_or_future_values():
    series = make_series()
    changed = series.copy()
    changed.iloc[10:] = 999999
    a, b = forecasting.make_features(series), forecasting.make_features(changed)
    month = series.index[10]
    pd.testing.assert_series_equal(a.loc[month].drop("target"), b.loc[month].drop("target"))


@pytest.mark.parametrize("months", [0, 2, 11])
def test_insufficient_data(months):
    with pytest.raises(forecasting.InsufficientDataError):
        forecasting.train(make_series(months))


@pytest.mark.parametrize("months", [12, 30])
def test_train_forecast_save_load(tmp_path, months):
    series = make_series(months)
    result = forecasting.load_or_train(series, tmp_path / "m.joblib")
    assert (tmp_path / "m.joblib").exists()
    assert result["test"]["date"].min() > series.index[len(series) // 2]
    again = forecasting.load_or_train(series, tmp_path / "m.joblib")
    future = forecasting.forecast(again, today=series.index[-1] + pd.Timedelta(days=40))
    assert len(future) == 2 and (future["predicted"] >= 0).all()
    with pytest.raises(forecasting.InsufficientDataError):
        forecasting.forecast(again, today="2030-01-01")


def test_current_month_excluded():
    frame = pd.DataFrame({"date": pd.to_datetime(["2026-01-05", "2026-02-05"]), "amount": [1.0, 2.0]})
    assert list(forecasting.monthly_series(frame, today="2026-02-10")) == [1.0]


def test_anomaly_and_insights(tmp_path):
    manager = ExpenseManager(tmp_path / "t.db")
    for day in range(1, 26):
        manager.add(100 + day, f"2026-03-{day:02d}", "food")
    big = manager.add(5000, "2026-03-26", "food")
    flagged = anomaly.detect(manager.all())
    assert flagged["id"].tolist() == [big]
    assert "typical" in flagged["reason"].iloc[0]
    assert anomaly.detect(manager.all().head(3)).empty
    assert anomaly.detect(manager.all().iloc[0:0]).empty
    manager.set_budget(5000)
    text = " ".join(insights.generate(manager.all(), manager.budget_status("2026-03-28"),
                                      99999, flagged, today="2026-03-28"))
    assert "Food" in text and "may exceed" in text and "unusually" in text
    manager.set_review(big, "expected")
    manager.delete(big)
    assert manager.reviews() == {}
