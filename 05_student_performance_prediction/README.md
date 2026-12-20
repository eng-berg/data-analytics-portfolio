# Student performance analysis and prediction (Python, pandas, scikit-learn)

**Business question.** What actually moves a student's exam performance: hours studied, previous results, sleep, practice papers, or extracurricular activity? And how well can performance be predicted from those five inputs before the exam happens?

## Headline numbers

Every number below is written to `outputs/metrics.json` by `src/train_model.py`.

| Metric | Value |
| --- | --- |
| Records | 10,000 |
| Features | 5 |
| Target | Performance Index (10 to 100, mean 55.225) |
| Train / test split | 8,000 / 2,000 |
| Linear regression, test R-squared | 0.9890 |
| Linear regression, 5-fold CV R-squared | 0.9887 (sd 0.0003) |
| Linear regression, test RMSE | 2.0206 |
| Linear regression, test MAE | 1.6111 |
| Ridge regression, test R-squared | 0.9890 |
| Random forest, test R-squared | 0.9869 |

## Dataset

"Student Performance (Multiple Linear Regression)" by nikhil7280 on Kaggle: <https://www.kaggle.com/datasets/nikhil7280/student-performance-multiple-linear-regression>

10,000 rows and six columns: Hours Studied, Previous Scores, Extracurricular Activities, Sleep Hours, Sample Question Papers Practiced, and the Performance Index target. Kaggle requires a sign-in, so `src/download_data.py` pulls an identical copy from a public GitHub mirror (<https://github.com/KatharinaZml/Student-Performance>) and checks the column names before keeping it.

## What was done

- Encoded the Yes/No extracurricular column, checked the distributions and the correlation matrix.
- Split 80/20 with a fixed random seed, standardised the features inside a pipeline so scaling never leaks across the split.
- Trained three models: ordinary least squares, ridge regression and a random forest, and compared them on the hold-out set and with 5-fold cross-validation.
- Read the coefficients to rank the drivers, and checked the residuals for structure.

## What the data shows

**Previous scores dominate, hours studied second.** In standardised coefficients, one standard deviation of Previous Scores moves the Performance Index by 17.64 points, and one standard deviation of Hours Studied by 7.40. Sleep adds 0.81, practice papers 0.55 and extracurricular activity 0.30. Correlation with the target: Previous Scores 0.9152, Hours Studied 0.3737.

**The relationship is almost linear.** Plain linear regression beats the random forest on every metric (0.9890 against 0.9869 R-squared, 2.02 against 2.20 RMSE), and ridge adds nothing over OLS, which means the model is not overfitting and there is no non-linear structure left to find.

**Read the R-squared with care.** 0.989 is unusually high for an education dataset. The target in this file behaves like a linear function of the five inputs, so the score says the data is clean and the relationship is simple, not that predicting student performance is a solved problem in the real world. The honest framing for an interview is: strong linear signal, well-specified model, and a dataset that is far cleaner than real school records.

## Charts

![Correlation matrix](charts/01_correlation_matrix.png)

![Standardised coefficients](charts/02_coefficients.png)

![Actual versus predicted](charts/03_actual_vs_predicted.png)

![Residual distribution](charts/04_residuals.png)

![Performance by hours studied](charts/05_performance_by_hours.png)

![Model comparison](charts/06_model_comparison.png)

## Repository layout

```
05_student_performance_prediction/
├── src/download_data.py    downloads the dataset and validates the columns
├── src/train_model.py      EDA, three models, metrics, six charts
├── data/sample/            2,000-row sample (committed)
├── charts/                 PNG charts
└── outputs/                metrics.json, model_comparison.csv, coefficients.csv, eda_summary.csv
```

## How to run

```bash
pip install -r requirements.txt
python src/download_data.py     # downloads the 10,000-row CSV
python src/train_model.py       # trains, evaluates, writes charts and outputs
```

With `data/raw/` empty the script falls back to the committed 2,000-row sample and prints a warning.
