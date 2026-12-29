# Interview questions and answers

**Describe the project.** An expense tracker with a SQLite store, Pandas analysis, a Streamlit dashboard,
monthly forecasting and unusual-expense detection.

**Why SQLite instead of JSON?** It has transactions, constraints and queries. JSON rewrites the whole file.

**How do you prevent SQL injection?** Values are passed as `?` parameters, never joined into the SQL.

**Where did you use OOP?** `Expense` is a dataclass that validates itself, `Database` hides SQL,
`ExpenseManager` holds the business rules.

**Why not a random train-test split?** It would train on future months to predict past ones.

**What is data leakage and how did you avoid it?** Using information unavailable at prediction time.
Lags and rolling averages are shifted, and a test checks that changing future values leaves features unchanged.

**Why compare with a baseline?** A model is only useful if it beats a simple guess.

**Your R² is negative. What does that mean?** On the test months the model is worse than a flat average.
The data has about 35 monthly points with random spikes. I report it instead of hiding it. Next steps:
more history, fixed costs such as rent modelled separately, or a simpler model.

**How did you choose the model?** Lowest MAE on time-ordered validation folds, then reported test scores.

**Why can Random Forest struggle with trends?** It cannot predict outside the range of its training targets.

**MAE or RMSE?** MAE is the typical error. RMSE weights large misses more.

**Why median and MAD for anomalies?** Outliers distort the mean and standard deviation but hardly the median.

**Why log-transform amounts?** Spending is right-skewed; the log makes it more symmetric.

**How does Isolation Forest work?** Random splits isolate unusual points in fewer steps.

**How accurate is your anomaly detection?** Unknown. There are no labelled examples, so users review flags.

**Is the data real?** The demo data is synthetic and labelled so.
