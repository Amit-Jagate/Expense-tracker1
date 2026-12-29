"""Monthly spending forecast with chronological evaluation (no random splitting)."""
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit

from . import eda

MIN_MONTHS = 12
LAGS = (1, 2, 3)
LAST_VALUE, MOVING_AVERAGE = "Baseline: last month", "Baseline: 3-month average"


class InsufficientDataError(ValueError):
    """Raised instead of producing an unreliable forecast."""


def monthly_series(frame, today=None) -> pd.Series:
    """Monthly totals of completed months. The current, partial month is excluded."""
    this_month = pd.Timestamp(today or date.today()).to_period("M")
    months = eda.period_totals(frame, "MS")
    if months.empty:
        return pd.Series(dtype=float)
    series = months.set_index("date")["amount"]
    return series[series.index.to_period("M") < this_month]


def make_features(series: pd.Series) -> pd.DataFrame:
    """Each row uses only months BEFORE the target month, which prevents data leakage."""
    data = pd.DataFrame({"target": series})
    for lag in LAGS:
        data[f"lag_{lag}"] = series.shift(lag)
    data["rolling_3"] = series.shift(1).rolling(3).mean()
    data["month_sin"] = np.sin(2 * np.pi * series.index.month / 12)
    data["month_cos"] = np.cos(2 * np.pi * series.index.month / 12)
    data["time_index"] = np.arange(len(series))
    return data.dropna(subset=[c for c in data.columns if c != "target"])


def _new_model(name):
    if name == "Linear Regression":
        return LinearRegression()
    if name == "Random Forest":
        return RandomForestRegressor(n_estimators=200, min_samples_leaf=2, random_state=42)
    return None


def _predict(name, model, X):
    if name == LAST_VALUE:
        return X["lag_1"].to_numpy()
    if name == MOVING_AVERAGE:
        return X["rolling_3"].to_numpy()
    return np.clip(model.predict(X), 0, None)


def _fit(name, X, y):
    model = _new_model(name)
    return model.fit(X, y) if model is not None else None


def train(series: pd.Series) -> dict:
    """Choose a model using training months only, then report scores on the latest months."""
    if len(series) < MIN_MONTHS or (series > 0).sum() < MIN_MONTHS * 0.75:
        raise InsufficientDataError(
            f"Forecasting needs at least {MIN_MONTHS} completed months of history, mostly with "
            f"spending. You have {int((series > 0).sum())} months with spending.")
    data = make_features(series)
    test_size = max(3, round(len(data) * 0.25))
    train_set, test_set = data.iloc[:-test_size], data.iloc[-test_size:]
    X_train, y_train = train_set.drop(columns="target"), train_set["target"]
    X_test, y_test = test_set.drop(columns="target"), test_set["target"]

    names = [LAST_VALUE, MOVING_AVERAGE, "Linear Regression", "Random Forest"]
    splitter = TimeSeriesSplit(n_splits=3, test_size=max(1, min(3, len(X_train) // 6)))
    rows, predictions = [], {}
    for name in names:
        cv_errors = []
        for fit_idx, val_idx in splitter.split(X_train):
            model = _fit(name, X_train.iloc[fit_idx], y_train.iloc[fit_idx])
            cv_errors.append(mean_absolute_error(y_train.iloc[val_idx],
                                                 _predict(name, model, X_train.iloc[val_idx])))
        predicted = _predict(name, _fit(name, X_train, y_train), X_test)
        predictions[name] = predicted
        rows.append({"model": name, "validation_MAE": float(np.mean(cv_errors)),
                     "test_MAE": float(mean_absolute_error(y_test, predicted)),
                     "test_RMSE": float(np.sqrt(mean_squared_error(y_test, predicted))),
                     "test_R2": float(r2_score(y_test, predicted))})
    scores = pd.DataFrame(rows)
    best = scores.loc[scores["validation_MAE"].idxmin(), "model"]
    X_all, y_all = data.drop(columns="target"), data["target"]
    return {
        "name": best,
        "model": _fit(best, X_all, y_all),  # refit on all months before forecasting
        "scores": scores,
        "test": pd.DataFrame({"date": test_set.index, "actual": y_test.to_numpy(),
                              "predicted": predictions[best]}),
        "series": series,
    }


def forecast(result: dict, today=None) -> pd.DataFrame:
    """Predict month by month until next calendar month. Refuse if the history is stale."""
    series = result["series"].copy()
    target = pd.Timestamp(today or date.today()).to_period("M") + 1
    gap = (target - series.index[-1].to_period("M")).n
    if gap > 3:
        raise InsufficientDataError(
            f"Your latest complete month is {series.index[-1]:%B %Y}. "
            "Add recent expenses to get a forecast.")
    rows = []
    for _ in range(gap):
        month = series.index[-1] + pd.offsets.MonthBegin(1)
        extended = pd.concat([series, pd.Series([np.nan], index=[month])])
        X = make_features(extended).drop(columns="target").iloc[[-1]]
        value = float(_predict(result["name"], result["model"], X)[0])
        series.loc[month] = value
        rows.append({"date": month, "predicted": value})
    return pd.DataFrame(rows)


def load_or_train(series: pd.Series, path) -> dict:
    """Reuse the saved model only if the monthly history has not changed."""
    path = Path(path)
    if path.exists():
        try:
            saved = joblib.load(path)  # only load model files created by this app
            if saved["series"].equals(series):
                return saved
        except Exception:  # damaged or made by another library version: retrain
            pass
    result = train(series)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(result, path)
    return result
