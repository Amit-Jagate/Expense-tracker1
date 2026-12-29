# Machine learning methodology

## Forecasting
1. Add up spending per month. The current, unfinished month is excluded.
2. Features: previous 1, 2 and 3 months, average of the previous 3, month as sine/cosine, time index.
   Each uses only earlier months, so there is no data leakage.
3. The latest 25% of months (at least 3) are the test set. No random splitting.
4. The model is chosen by MAE on expanding-window validation folds inside the training months,
   so the test months do not influence the choice.
5. The chosen model is refit on all months and saved with Joblib. It is retrained when the history changes.
6. Test scores are for one month ahead. Forecasting two months ahead feeds a prediction back in,
   so it is less reliable.
7. At least 12 completed months are required. A forecast is refused if the history is over 3 months old.

## Metrics
- MAE: average size of the error, in rupees.
- RMSE: like MAE but punishes large errors more.
- R²: 1 is perfect, 0 equals predicting the average, below 0 is worse than the average.

## Results on the synthetic data (on 29 December 2026)
| Model | Validation MAE | Test MAE | Test RMSE | Test R² |
|---|---|---|---|---|
| Last month | 4636 | 7666 | 9628 | -1.44 |
| 3-month average | 4287 | 5956 | 7629 | -0.53 |
| Linear Regression | 9385 | 6833 | 8308 | -0.82 |
| **Random Forest (chosen)** | 3978 | 5289 | 7036 | -0.30 |

All R² values are negative, so none of the models explains monthly variation well. This is expected with
about 35 noisy monthly points. These numbers say nothing about real spending.

## Anomaly detection
Amounts are log-transformed, then compared with the median of their category using the modified
z-score `0.6745 * (x - median) / MAD`. Values above 3.5 are flagged, high side only. Median and MAD are
used because a few huge values barely move them. Isolation Forest (50+ records) is a second opinion.
There are no true labels, so accuracy cannot be measured and none is claimed.
