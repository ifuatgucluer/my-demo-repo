# Python API and Usage Documentation

This document describes every Python command-line utility in `my-demo-repo`. Unless noted otherwise, commands are run from the repository root with the virtual environment activated.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install numpy pandas matplotlib scikit-learn xgboost lightgbm tabulate joblib
```

The official competition dataset should be downloaded separately. The repository does not include competition data.

## Common data contract

Training data normally contains `Loan_Status` with `Y`/`N` labels. `Loan_ID` is an identifier and should not be used as a model feature. Typical predictors include `Gender`, `Married`, `Dependents`, `Education`, `Self_Employed`, `ApplicantIncome`, `CoapplicantIncome`, `LoanAmount`, `Loan_Amount_Term`, `Credit_History`, and `Property_Area`.

---

## `loan_prediction_data_audit.py`

### Purpose

Profiles a training CSV and generates a Markdown report plus PNG visualizations. The script uses Matplotlib's non-interactive `Agg` backend, so it works on servers without a display.

### Command

```bash
python python/loan_prediction_data_audit.py \
  --train data/train.csv \
  --output reports/data_audit.md \
  --chart-dir reports/charts
```

### Arguments

| Argument | Required | Default | Description |
|---|---:|---|---|
| `--train` | yes | — | Training CSV path. |
| `--output` | no | `loan_prediction_data_audit.md` | Markdown report path. |
| `--chart-dir` | no | `audit_charts` | Directory for generated PNG files. |

### Outputs

`missing_values.png`, `target_distribution.png`, `numeric_distributions.png`, and `correlation_heatmap.png` are created when their required columns/data are available. The report includes row/column counts, duplicate counts, target balance, missingness, numeric summaries, and categorical frequencies.

---

## `loan_prediction_preprocess.py`

### Purpose

Creates model-ready train and test matrices while preventing preprocessing leakage. Medians, modes, and category vocabularies are learned from training data only.

### Command

```bash
python python/loan_prediction_preprocess.py \
  --train data/train.csv \
  --test data/test.csv \
  --output-dir processed_data
```

### Outputs

- `train_processed.csv`: one-hot encoded training features plus `Loan_ID` and `Loan_Status`.
- `test_processed.csv`: matching one-hot encoded test features plus `Loan_ID`.
- `preprocessing_summary.json`: learned fill values, category vocabularies, row counts, and feature count.

The `Dependents` value `3+` is converted to numeric `3`. Unknown test categories are handled by reindexing the test matrix to the training feature columns.

---

## `loan_prediction_model_comparison.py`

### Purpose

Compares Logistic Regression, Random Forest, and HistGradientBoosting using five-fold stratified cross-validation.

### Command

```bash
python python/loan_prediction_model_comparison.py \
  --train data/train.csv \
  --report reports/model_comparison.csv
```

### Output schema

The report contains `model`, `accuracy_mean`, `accuracy_std`, `f1_mean`, and `roc_auc_mean`. Models use an imputation, scaling, and one-hot encoding pipeline fitted inside each cross-validation fold.

---

## `loan_prediction_feature_engineered_solution.py`

### Purpose

Generates a competition submission using feature engineering and a weighted XGBoost, LightGBM, and Logistic Regression ensemble.

### Command

```bash
python python/loan_prediction_feature_engineered_solution.py \
  --train data/train.csv \
  --test data/test.csv \
  --output submission_feature_engineered.csv
```

### Feature groups

The script creates total income, income ratios, loan-to-income burden, estimated payment burden, dependent-adjusted loan amount, log transformations, and categorical interactions involving credit history, education, property area, employment, marital status, and dependents. It selects a probability threshold from seven-fold out-of-fold predictions.

### Output schema

The submission contains exactly `Loan_ID` and `Loan_Status` with `Y`/`N` predictions.

---

## `loan_prediction_error_analysis.py`

### Purpose

Measures out-of-fold classification quality across a threshold grid and exports validation errors.

### Command

```bash
python python/loan_prediction_error_analysis.py \
  --train data/train.csv \
  --report reports/error_analysis_metrics.csv \
  --errors reports/out_of_fold_errors.csv
```

### Outputs

The metrics CSV contains `threshold`, `accuracy`, `f1`, `precision`, and `recall`. The errors CSV includes the identifier when available, actual/predicted status, predicted probability, confidence, and `is_error`.

---

## `loan_prediction_inference.py`

### Purpose

Trains a reusable Logistic Regression pipeline and scores new applicant records from CSV or JSON. The fitted preprocessing and classifier are stored together in a Joblib artifact.

### Train a model

```bash
python python/loan_prediction_inference.py train \
  --train data/train.csv \
  --model artifacts/loan_model.joblib
```

### Score records

```bash
python python/loan_prediction_inference.py predict \
  --model artifacts/loan_model.joblib \
  --input examples/applicant.json \
  --output reports/predictions.csv
```

If `--output` is omitted, predictions are printed as JSON. The output contains `Loan_Status` and `approval_probability`.

---

## `loan_prediction_drift_check.py`

### Purpose

Checks whether train and test distributions differ before modeling. Numeric columns use PSI based on train quantile bins. Categorical columns use absolute category-share differences.

### Command

```bash
python python/loan_prediction_drift_check.py \
  --train examples/drift_sample/train.csv \
  --test examples/drift_sample/test.csv \
  --output reports/data_drift_report.csv
```

### Severity interpretation

- Numeric PSI `< 0.10`: low drift; `0.10–0.25`: medium; `>= 0.25`: high.
- Categorical share difference `< 0.10`: low; `0.10–0.20`: medium; `>= 0.20`: high.

The thresholds are screening heuristics, not proof of data quality. Investigate high scores with domain context.

---

## `evaluation.py`

### Purpose

Evaluates predictions against labeled ground truth. It supports CSV and JSON files, normalizes `Y/N`, `Yes/No`, and `1/0` labels, and calculates classification metrics.

### Command

```bash
python python/evaluation.py \
  --truth validation_truth.csv \
  --predictions validation_predictions.csv \
  --truth-column Loan_Status \
  --prediction-column Loan_Status \
  --probability-column approval_probability \
  --output reports/evaluation.json
```

### Output metrics

The JSON report contains row count, accuracy, precision, recall, F1, confusion matrix, a per-class classification report, and ROC-AUC when a valid probability column and both classes are present.

---

## `loan_prediction_fairness_report.py`

### Purpose

Produces descriptive subgroup diagnostics for labeled loan predictions. The utility compares model quality and positive prediction rates across values of applicant attributes, making it easier to identify performance gaps that an overall score can hide.

### Command

```bash
python python/loan_prediction_fairness_report.py \
  --truth validation_truth.csv \
  --predictions validation_predictions.csv \
  --group-columns Gender Education Property_Area \
  --reference-values Gender=Male Education=Graduate \
  --output reports/fairness_report.json
```

### Arguments and output

`--truth` and `--predictions` accept CSV or JSON files. `--truth-column` and `--prediction-column` default to `Loan_Status`. `--group-columns` accepts one or more columns and defaults to `Gender`, `Education`, and `Property_Area`. Missing group values are represented as `<missing>`. `--reference-values` accepts zero or more `GROUP=VALUE` pairs. If a group has no explicit reference, the category with the highest predicted positive rate is selected automatically and included in `reference_values` in the output.

The JSON output includes an `overall` row and a `groups` array. Each subgroup row contains `rows`, actual and predicted positive rates, accuracy, precision, recall, F1, error rate, `accuracy_gap_vs_overall`, and `predicted_positive_rate_gap_vs_overall`. It also contains `reference_value`, **statistical parity difference** (`subgroup predicted-positive rate - reference predicted-positive rate`), and **disparate impact** (`subgroup predicted-positive rate / reference predicted-positive rate`). A reference subgroup has SPD `0.0` and DI `1.0`; DI is `null` when the reference predicted-positive rate is zero. These are model-monitoring diagnostics, not legal or policy conclusions. Check sample sizes, confidence intervals, data quality, and applicable fairness requirements before using the results in a decision process.

---

## `loan_prediction_calibration.py`

### Purpose

Checks whether predicted approval probabilities match observed outcomes. This is useful when the probability itself will drive review prioritization, pricing, or threshold decisions rather than only the final `Y`/`N` class.

### Command

```bash
python python/loan_prediction_calibration.py \
  --truth validation_truth.csv \
  --predictions validation_predictions.csv \
  --probability-column approval_probability \
  --bins 10 \
  --output reports/calibration_report.json
```

### Output

The JSON report includes `brier_score`, `log_loss`, `expected_calibration_error`, and a `bins` array. Each fixed-width bin contains its probability range, row count, mean predicted probability, observed positive rate, and absolute calibration gap. Brier score, log loss, and ECE are lower-is-better measures. Empty bins are retained with `null` statistics. Probability values must be numeric and between `0` and `1`.

Calibration should be evaluated on an independent validation or test set. A model can have good ranking metrics such as ROC-AUC while still producing poorly calibrated probabilities.

---

## `ai_adaptive_quiz_engine.py`

### Purpose

Builds a personalized practice session with transparent active-learning heuristics. It maintains a Beta(1, 1) posterior per topic, estimates mastery and uncertainty from answer history, and selects questions that balance uncertainty, difficulty alignment, novelty, and topic diversity.

### Command

```bash
python python/ai_adaptive_quiz_engine.py \
  --questions examples/questions.json \
  --history examples/answer_history.json \
  --n-questions 10 \
  --already-asked q001 q002 \
  --output reports/adaptive_quiz_session.json
```

The question bank requires `id`, `topic`, `prompt`, and numeric `difficulty` between `0` and `1`. Answer history requires `topic` and boolean-like `correct`; an optional positive `weight` can emphasize an observation. The output contains selected questions, per-topic `mastery`, `uncertainty`, posterior `alpha`/`beta`, and a selection reason for every question. The engine is intentionally transparent and does not require an external LLM. Use a teacher-verified bank and review question quality, accessibility, and curriculum alignment before competition use.

---

## `ai_quiz_quality_analyzer.py`

### Purpose

Audits a question bank before adaptive practice or a school competition. It uses TF-IDF cosine similarity as a transparent semantic-similarity heuristic to flag repeated prompts, and combines that signal with metadata, topic-balance, and difficulty checks.

### Command

```bash
python python/ai_quiz_quality_analyzer.py \
  --questions examples/questions.json \
  --threshold 0.8 \
  --output reports/quiz_quality_report.json
```

The question bank requires `id`, `topic`, `prompt`, and a `difficulty` value between `0` and `1`. Optional `options` can be a JSON list or a pipe-delimited string in CSV. The report contains topic counts, valid difficulty statistics, metadata issues, similar question pairs with cosine scores, and quality flags. Similarity is lexical and language-sensitive; it is a screening signal, not a factuality, ambiguity, or plagiarism determination. Have educators verify questions before use.

---

## `loan_prediction_counterfactual.py`

### Purpose

Generates local, AI-oriented counterfactual explanations from a saved inference artifact. For an applicant below a target probability threshold, it searches bounded changes to one or two features and returns scenarios that cross the threshold with the fewest changed features.

### Command

```bash
python python/loan_prediction_counterfactual.py \
  --model artifacts/loan_model.joblib \
  --input applicant.json \
  --threshold 0.5 \
  --max-changes 2 \
  --explanation-method shap \
  --max-scenarios 5 \
  --output reports/counterfactual_explanations.json
```

### Output and safety notes

Install the optional dependency with `pip install -r requirements-explainability.txt`. The default `--explanation-method none` path does not import SHAP. With `--explanation-method shap`, the JSON object also includes `explanation.method`, `base_value`, `model_output`, and ranked `feature_contributions` containing each feature’s local SHAP value. The output otherwise contains the current probability and status, target probability, and ranked `scenarios`. Each scenario contains `changes`, the resulting probability, probability gain, changed features, and a distance equal to the number of changed features. Numeric alternatives are local perturbations of the input; categorical alternatives come from the saved encoder where available. The search is intentionally bounded and model-specific: it does not prove causality, feasibility, or approval eligibility. Do not use it to recommend changes to protected attributes, and validate any action with domain, fairness, and regulatory review.

---

## `ai_quiz_tournament_simulator.py`

### Purpose

Runs a reproducible Monte Carlo simulation of a school quiz tournament. Each team has topic-level mastery and each question has a topic, difficulty, and point value. A transparent probability model converts the mastery/difficulty gap into a Bernoulli correctness probability; the simulator estimates competitive outcomes across many sampled tournaments.

### Input schema

Teams are supplied as a JSON array (or a single JSON object) with a unique `team_id` and a `mastery` object whose topic values are numbers in `[0, 1]`:

```json
[
  {"team_id": "Team A", "mastery": {"history": 0.8, "science": 0.6}},
  {"team_id": "Team B", "mastery": {"history": 0.5, "science": 0.9}}
]
```

Questions use `id`, `topic`, `difficulty` in `[0, 1]`, and positive numeric `points`:

```json
[{"id": "q1", "topic": "history", "difficulty": 0.4, "points": 2}]
```

### Command

```bash
python python/ai_quiz_tournament_simulator.py \
  --teams examples/teams.json \
  --questions examples/questions.json \
  --simulations 5000 \
  --seed 42 \
  --output reports/quiz_tournament_simulation.json
```

At least two teams, one or more questions, and 100 or more simulations are required. The same seed and inputs produce the same result. Team IDs and question IDs must be unique.

### Simulation policy and outputs

For a team-question pair, the base probability is `0.5 + 0.8 * (mastery - difficulty)`, clipped to `[0.05, 0.95]`. A correct response earns the question’s points and an incorrect response earns zero. The highest score wins; exact top-score ties are recorded as ties and each tied team receives an equal fractional win. The output contains per-team `win_probability`, `average_score`, `score_std`, and simulation-based `expected_rank`, plus `favorite_team`, `tie_rate`, `competitive_balance`, run metadata, and a human-readable `policy`. Competitive balance is `1 - (maximum win probability - minimum win probability)` and is bounded to `[0, 1]`.

Use this tool to compare question-bank designs and stress-test assumed mastery levels. It is an interpretable educational simulation, not a cognitive model or an objective ranking of real students or schools; validate assumptions with educators and observed results.

---

## Reproducibility notes

Use the same source data, Python package versions, and command arguments when comparing results. Competition leaderboard scores may differ from local metrics because the evaluation labels are hidden. These scripts are educational examples and should not be used as the sole basis for lending decisions.

---

## `sanayi_ekonomi_ai.py` and SanayiEkonomiAI MVP modules

### Purpose

Runs an offline, explainable industrial financial analysis using five calculation modules and a deterministic insight layer. The MVP does not call external data sources or an LLM, which keeps sample runs reproducible and safe for CI.

### Command

```bash
python python/sanayi_ekonomi_ai.py \
  --input data/simulated/sample_company.json \
  --output reports/industrial_financial_report.json
```

### Input contract

The input is a JSON object containing:

- `company`: name, sector, and currency metadata.
- `as_of`: ISO date used as the analysis reference date.
- `starting_cash`: non-negative cash balance.
- `debt_ratio`: optional leverage ratio used by early warnings.
- `obligations`: records with positive `amount`, `due_date`, optional `paid_amount`, `invoice_date`, and `paid_date`.
- `transactions`: records with ISO `date`, positive `amount`, and `kind` equal to `inflow` or `outflow`.
- `break_even`: `fixed_costs`, `variable_cost_per_unit`, `sale_price_per_unit`, `planned_units`, and `capacity_units`.
- `sector_records`: records with `sector`, `debt_ratio`, `net_margin`, `receivable_days`, `payable_days`, and `capacity_utilization`.
- `data_provenance`: optional source/type/update metadata. The included sample is explicitly `simulated`.

### Module outputs

`modules/debt_analysis/analyzer.py` reports outstanding obligations, overdue amount/count/ratio, average collection days, 90-day due amount, and cash-to-short-term-due coverage. `modules/break_even/analyzer.py` reports contribution margin, break-even units/revenue, operating profit, safety margin, capacity utilization, and two simple sensitivities. `modules/cash_flow/forecast.py` reports historical average daily net flow, projected cash and shortfall at 30, 60, 90, and 180 days, plus assumptions. `modules/sector_analysis/benchmark.py` calculates descriptive unweighted sector averages and the highest debt-ratio sector. `modules/early_warning/risk.py` applies documented weighted thresholds and returns a score from 0 to 100, a risk level, and alert explanations.

The `ai_engine/insights.py` layer generates a financial summary, at most three top risks, optimistic/base/pessimistic cash scenarios, and management recommendations. It is intentionally rule-based and explainable; the output is not a guaranteed forecast or a credit rating.

### Data and safety notes

`data/simulated/sample_company.json` is synthetic demonstration data. Do not combine it with public statistics without preserving source, period, retrieval date, currency, and reported/estimated/simulated status. Production use requires accounting reconciliation, access controls, audit logs, encryption, secrets management, and review by finance professionals. Never commit database passwords or API keys.

---

## `daily_life_budget_planner.py`

### Purpose

Analyzes common household-budget pressure using transparent rules: income, rent and groceries, recurring subscriptions, debt payments, category budgets, monthly surplus, and emergency-fund runway. It is a daily-life analogue of the industrial early-warning utilities and is intended for education and planning, not personalized financial advice.

### Command

```bash
python python/daily_life_budget_planner.py \
  --input data/simulated/daily_budget_sample.json \
  --output reports/daily_budget_report.json
```

### Input contract

All amounts are monthly and must use the same currency. The JSON object accepts `currency`, an `income` array with `amount`, an `expenses` array with `category`, `amount`, optional `essential` and `recurring` flags, a `debts` array with `monthly_payment`, optional `category_budgets`, and `emergency_fund`:

```json
{
  "currency": "TRY",
  "income": [{"source": "salary", "amount": 42000}],
  "expenses": [{"category": "rent", "amount": 15000, "essential": true}],
  "debts": [{"name": "consumer_loan", "monthly_payment": 3200}],
  "category_budgets": {"groceries": 7500},
  "emergency_fund": 30000
}
```

### Outputs and policy

The report includes monthly income, expenses, debt payments, total outflow, surplus, savings rate, essential/discretionary split, recurring subscription total, emergency runway in months, category totals, category overruns, risk score/level, alerts, and recommendations. The default screening rules flag a deficit, savings below 10%, an emergency fund below three months of essential costs, debt payments above 35% of income, and category overspending. These thresholds are explicit heuristics and should be adjusted to a household’s context; they are not a credit score or financial recommendation.

---

## `ai_expense_categorizer.py`

### Purpose

Classifies everyday transaction descriptions into practical spending categories using TF-IDF cosine similarity against transparent category prototypes. It does not call an external LLM or transmit financial data.

### Command and input

```bash
python python/ai_expense_categorizer.py \
  --input data/simulated/daily_transactions_sample.json \
  --output reports/expense_categories.json
```

The input is either a JSON array or an object containing `transactions`. Each transaction requires a non-empty `description` and a non-negative `amount`. Categories include housing, groceries, utilities, transport, health, education, dining, shopping, subscriptions, financial, entertainment, and other.

### Output

Each transaction receives `predicted_category`, `confidence`, and `review_required`. The report also includes category totals, a low-confidence count, and the `tfidf-prototype` method declaration. Low confidence is a review signal, not proof that the prediction is wrong; multilingual descriptions, abbreviations, merchant aliases, and mixed purchases can reduce similarity.

---

## `daily_transaction_monitor.py`

### Purpose

Finds recurring household payments and potentially unusual merchant amounts from dated transactions. This supports monthly budget reviews, subscription audits, and manual investigation of unexpected charges.

### Command and input

```bash
python python/daily_transaction_monitor.py \
  --input data/simulated/daily_transactions_sample.json \
  --output reports/transaction_monitor.json \
  --z-threshold 2.0
```

Each transaction requires ISO `date`, `merchant`, and a non-negative `amount`. A merchant is treated as recurring when it has at least two records with roughly monthly gaps of 20–40 days and limited interval variation. Amount anomalies use merchant-level dispersion and a 1.5× average guardrail. The report includes recurring payment summaries, amount anomalies, counts, and the screening policy.

These flags are not fraud determinations. Confirm dates, refunds, tax, currency conversion, shared accounts, and bank records before taking action.

---

## `visualize_expense_categories.py`

### Purpose

Creates a headless Matplotlib stacked bar chart of monthly expense totals from the JSON output generated by `ai_expense_categorizer.py`.

### Command

```bash
python python/visualize_expense_categories.py \
  --report reports/expense_categories.json \
  --output reports/monthly_expense_categories.png
```

The input report must contain categorized transactions with ISO `date`, non-negative `amount`, and `predicted_category`. The utility groups transactions by `YYYY-MM`, returns the same totals through `monthly_category_totals`, and writes a PNG chart. It does not infer missing dates or replace accounting reconciliation.

---

## `ai_monthly_budget_forecast.py`

### Purpose

Forecasts the next month’s category spending from the visualizer/categorizer JSON report. Recent months receive larger weights, and the recommended budget adds half a population standard deviation as a simple volatility buffer. This is an explainable AI-assisted heuristic, not a guaranteed forecast.

### Command

```bash
python python/ai_monthly_budget_forecast.py \
  --report reports/expense_categories.json \
  --monthly-income 42000 \
  --savings-target 0.10 \
  --annual-inflation-rate 0.30 \
  --seasonality-indices '{"04":1.00,"12":1.20}' \
  --output reports/next_month_budget_forecast.json
```

The report may contain `monthly_totals` directly or categorized transactions with ISO dates; the latter are aggregated automatically. Output includes forecast month, recent history, raw category forecasts, inflation-adjusted forecasts, recommended budgets, volatility buffers, trends, total forecast, spending target, and optimization recommendations. `annual_inflation_rate` must be greater than `-1`; it is converted to a monthly compound factor with `(1 + annual_rate) ** (1/12)`. `seasonality_indices` maps month numbers such as `"04"` or `"12"` to positive multipliers; the next month’s multiplier is applied after the trend forecast. These are explicit assumptions, not observed official inflation or guaranteed seasonal effects.

---

## `send_monthly_expense_email.py` and cron template

The email script attaches the generated category report, optional forecast JSON, optional PNG chart, and any number of additional files passed with repeatable `--attachment` options. It uses `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_USE_SSL`, `REPORT_EMAIL_FROM`, and `REPORT_EMAIL_TO` from the environment. Use `--dry-run` to validate attachments without network access:

```bash
python python/send_monthly_expense_email.py \
  --report reports/expense_categories.json \
  --forecast reports/next_month_budget_forecast.json \
  --chart reports/monthly_expense_categories.png \
  --attachment reports/transaction_monitor.json \
  --recipient owner@example.com \
  --dry-run
```

`cron/monthly_expense_report.cron` is a deployment template for the first day of each month at 08:00. It uses `flock`, absolute-path placeholders, and a protected `.env` file containing `ANNUAL_INFLATION_RATE` and `SEASONALITY_INDICES`. It is not installed automatically in the sandbox, and no credentials belong in Git. Sending reports is an external side effect; test with `--dry-run` and validate recipients before installing the cron entry.

On a persistent Linux host, run `scripts/install_monthly_expense_cron.sh /absolute/repo /absolute/repo/.venv/bin/python /absolute/repo/.env` after configuring and protecting `.env`. The installer validates `MONTHLY_INCOME`, `ANNUAL_INFLATION_RATE`, `SEASONALITY_INDICES`, `SMTP_HOST`, and `REPORT_EMAIL_TO`, then replaces only its own marked crontab entry. The sandbox does not provide durable cron execution, so this repository change supplies the deployable setup but does not claim that an email schedule is active here.

The weekly variant runs on Mondays at 08:00, produces `reports/weekly/transaction_monitor.json`, and attaches it with `--attachment`. The opt-in `.github/workflows/auto-merge.yml` workflow enables squash auto-merge only for same-repository PRs targeting `main` that carry the `automerge` label; required status checks and branch protection remain authoritative.
