# What changed and why
| Change | Why |
|---|---|
| Delete/update use a permanent ID and check it | Entering 0 or -1 used to delete the wrong record |
| Update validates like Add | Bad dates and negative amounts could be saved |
| Every change is saved at once | Changes were lost without "save" |
| Future dates are rejected | An expense that has not happened is usually a typing mistake |
| Categories are lower-cased and trimmed | `Food` and `food` were counted separately |
| JSON replaced by SQLite | Safer writes, queries, shows SQL skill |
| `SQL ?` placeholders | Prevents SQL injection |
| Code split into modules and classes | Easier to read and test |
| Menu option 6 is now "Export to CSV" | Saving became automatic |
| Exports escape text starting with `=` | Stops spreadsheets running it as a formula |

## Why each technology
- **SQLite**: a real SQL database with nothing to install.
- **Pandas / NumPy**: grouping, resampling and fast maths.
- **Streamlit / Plotly**: interactive dashboard using only Python.
- **scikit-learn / Joblib**: standard models, and saving them.
- **Pytest**: repeatable proof that features work.
