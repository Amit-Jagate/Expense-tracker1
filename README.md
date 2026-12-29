# Intelligent Expense Analytics and Spending Forecasting System

Track expenses, analyse spending, set budgets, forecast monthly spending and flag unusual transactions.

## Features
- Add, view, update, delete, search and filter expenses (saved automatically in SQLite)
- Custom categories, overall and per-category monthly budgets
- CSV import; CSV and Excel export; migration from the old `expense.json`
- Exploratory analysis, Plotly dashboard with 7 pages, automated insights
- Forecasting (baselines, Linear Regression, Random Forest) and anomaly detection

## Run on Windows
Install Python 3.11 or newer (tick "Add to PATH"), then double-click `run_dashboard.bat`, or:

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    streamlit run app.py

Other commands: `python main.py` (menu), `python analytics.py`, `python charts.py`, `python -m pytest`.

Turn on **Use synthetic demo data** in the sidebar to try it with about 1,000 computer-generated
transactions (2024 to 2026). They are **not real financial data** and use a separate database.

## Your old records
`data/expense.json` is copied into `data/expenses.db` on first run and is never modified.

## Folder structure
    app.py                 Streamlit dashboard
    main.py                command-line menu
    analytics.py, charts.py
    expense_tracker/
      utils.py             paths and validation
      database.py          SQL (SQLite)
      manager.py           expenses, budgets, import/export, migration
      preprocessing.py     cleaning
      eda.py               analysis
      visualization.py     Plotly charts
      forecasting.py       machine learning
      anomaly.py           unusual expense detection
      insights.py          text insights
    scripts/               synthetic data generator
    data/  models/  tests/  docs/

## Screenshots
Not added yet. After running the app, save them in `docs/screenshots/` and link them here.

## Limitations
- Single user, one currency (₹ in the dashboard), no login.
- Forecasts use little data (one point per month) and have large errors.
- A month with no records is treated as zero spending.
- Anomaly flags are statistical hints, not fraud detection. A regular large bill in a mixed
  category can be flagged.
- If you edit a migrated record and press "Migrate" again, the original JSON row is added back.

## Future improvements
Recurring expenses, per-month budgets, more history for better models, user accounts, bank statement parsing.

See `docs/METHODOLOGY.md`, `docs/CHANGES.md` and `docs/INTERVIEW_QA.md`.
