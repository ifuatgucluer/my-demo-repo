# Loan Prediction ML Toolkit

A reproducible machine-learning toolkit for the Analytics Vidhya Loan Prediction dataset. The repository contains independent utilities for data auditing, visualization, leakage-safe preprocessing, model comparison, and ensemble-based prediction.

> **Dataset note:** The competition CSV files are intentionally not committed to this repository. Download them from the authorized competition source and pass their local paths to the scripts.

## Highlights

- Leakage-safe preprocessing: imputation statistics and category vocabularies are learned from `train.csv` only.
- Automated data-quality report with missing-value, duplicate, target-balance, and category analysis.
- Matplotlib charts generated in a headless environment.
- Reproducible model comparison with stratified cross-validation.
- Feature-engineered XGBoost + LightGBM + Logistic Regression ensemble.
- Clear command-line interfaces and machine-readable outputs.

## Repository structure

```text
.
├── python/
│   ├── evaluation.py
│   ├── loan_prediction_data_audit.py
│   ├── loan_prediction_drift_check.py
│   ├── loan_prediction_error_analysis.py
│   ├── loan_prediction_inference.py
│   ├── loan_prediction_model_comparison.py
│   ├── loan_prediction_preprocess.py
│   ├── loan_prediction_feature_engineered_solution.py
│   ├── loan_prediction_fairness_report.py
│   ├── loan_prediction_calibration.py
│   ├── loan_prediction_counterfactual.py
│   ├── ai_adaptive_quiz_engine.py
│   ├── ai_quiz_quality_analyzer.py
│   └── ai_quiz_tournament_simulator.py
├── examples/drift_sample/
│   ├── train.csv
│   └── test.csv
├── docs/API.md
├── tests/
│   ├── conftest.py
│   └── test_python_scripts.py
├── pytest.ini
├── requirements-dev.txt
├── README.md
├── pom.xml
└── deneme.iml
```

## Installation

Python 3.10+ is recommended:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install numpy pandas matplotlib scikit-learn xgboost lightgbm tabulate
```

## 1. Generate a data audit and visualizations

```bash
python python/loan_prediction_data_audit.py \
  --train path/to/train.csv \
  --output reports/loan_prediction_data_audit.md \
  --chart-dir reports/charts
```

The command creates:

- a Markdown data-quality report,
- `missing_values.png`,
- `target_distribution.png`,
- `numeric_distributions.png`, and
- `correlation_heatmap.png` when the relevant columns are available.

## 2. Preprocess train and test data

```bash
python python/loan_prediction_preprocess.py \
  --train path/to/train.csv \
  --test path/to/test.csv \
  --output-dir processed_data
```

Outputs:

- `processed_data/train_processed.csv`
- `processed_data/test_processed.csv`
- `processed_data/preprocessing_summary.json`

Numeric missing values are filled with training-set medians. Categorical missing values are filled with training-set modes, and categorical variables are one-hot encoded using categories learned from the training data. `Loan_ID` is preserved for submissions and `Loan_Status` is preserved only in the processed training file.

## 3. Compare baseline models

```bash
python python/loan_prediction_model_comparison.py \
  --train path/to/train.csv \
  --report reports/model_comparison_report.csv
```

The utility evaluates Logistic Regression, Random Forest, and HistGradientBoosting using five-fold stratified cross-validation and reports accuracy, F1, ROC-AUC, and variability.

## 4. Train the feature-engineered ensemble

```bash
python python/loan_prediction_feature_engineered_solution.py \
  --train path/to/train.csv \
  --test path/to/test.csv \
  --output submission_feature_engineered.csv
```

The ensemble adds income, repayment-burden, log-transformed, and categorical-interaction features. It combines XGBoost, LightGBM, and Logistic Regression probabilities and selects a classification threshold from out-of-fold predictions.

## 5. Analyze out-of-fold errors and thresholds

```bash
python python/loan_prediction_error_analysis.py \
  --train path/to/train.csv \
  --report reports/error_analysis_metrics.csv \
  --errors reports/out_of_fold_errors.csv
```

This utility evaluates probability thresholds from 0.25 to 0.75, reports accuracy/F1/precision/recall, calculates OOF ROC-AUC, and exports the rows that the validation model classified incorrectly.

## 6. Save and reuse a model for inference

```bash
pip install joblib
python python/loan_prediction_inference.py train \
  --train path/to/train.csv \
  --model artifacts/loan_model.joblib

python python/loan_prediction_inference.py predict \
  --model artifacts/loan_model.joblib \
  --input applicant.json \
  --output predictions.csv
```

The inference utility stores the preprocessing pipeline and classifier together, validates required input columns, and adds both `Loan_Status` and `approval_probability` to the output.

## 7. Check train/test data drift

```bash
python python/loan_prediction_drift_check.py \
  --train path/to/train.csv \
  --test path/to/test.csv \
  --output reports/data_drift_report.csv
```

The utility uses Population Stability Index for numeric columns and category-share differences for categorical columns. Scores are labeled `low`, `medium`, or `high` to help identify distribution changes before training.

### Run with the included example data

```bash
python python/loan_prediction_drift_check.py \
  --train examples/drift_sample/train.csv \
  --test examples/drift_sample/test.csv \
  --output reports/example_drift_report.csv
```

The sample test data intentionally has a somewhat different distribution from the sample training data so that the report demonstrates drift flags. These files are synthetic examples for testing the script, not competition data.

## 8. Evaluate model predictions

```bash
python python/evaluation.py \
  --truth validation_truth.csv \
  --predictions validation_predictions.csv \
  --output reports/evaluation.json
```

The evaluation report includes accuracy, precision, recall, F1, confusion matrix, per-class metrics, and ROC-AUC when `approval_probability` is available.

## 9. Inspect subgroup performance

```bash
python python/loan_prediction_fairness_report.py \
  --truth validation_truth.csv \
  --predictions validation_predictions.csv \
  --group-columns Gender Education Property_Area \
  --reference-values Gender=Male Education=Graduate \
  --output reports/fairness_report.json
```

The report compares accuracy, precision, recall, F1, error rate, actual positive rate, and predicted positive rate for each requested subgroup. It also records accuracy and predicted-positive-rate gaps relative to the overall sample, plus **statistical parity difference (SPD)** and **disparate impact (DI)** relative to each group’s reference value. Use `GROUP=VALUE` syntax for explicit reference categories; if omitted, the category with the highest predicted positive rate is selected and recorded. This is a descriptive diagnostic for model development, not a legal fairness certification; investigate small groups and domain context before drawing conclusions.

## 10. Check probability calibration

```bash
python python/loan_prediction_calibration.py \
  --truth validation_truth.csv \
  --predictions validation_predictions.csv \
  --probability-column approval_probability \
  --bins 10 \
  --output reports/calibration_report.json
```

The calibration report contains Brier score, log loss, expected calibration error (ECE), and fixed-width reliability bins. Each bin compares the mean predicted probability with the observed positive rate. Lower Brier score, log loss, and ECE generally indicate better-calibrated probabilities; calibration should be checked on an independent validation set rather than the training data.

## 11. Generate AI-oriented counterfactual explanations

```bash
python python/loan_prediction_counterfactual.py \
  --model artifacts/loan_model.joblib \
  --input applicant.json \
  --threshold 0.5 \
  --max-changes 2 \
  --explanation-method shap \
  --output reports/counterfactual_explanations.json
```

Install the optional SHAP dependency when local feature attributions are needed:

```bash
pip install -r requirements-explainability.txt
```

The tool searches bounded one- and two-feature what-if scenarios and returns the smallest changes that cross the requested approval-probability threshold. With `--explanation-method shap`, it also reports the SHAP base value, model output, and ranked local feature contributions for the applicant. Numeric features receive local perturbations; categorical alternatives are read from the saved one-hot encoder when available. These are model explanations, not promises of approval or recommendations to change protected characteristics. Review feasibility, causality, fairness, and lending regulations before acting on any scenario.

## 12. Build an AI adaptive quiz session

```bash
python python/ai_adaptive_quiz_engine.py \
  --questions examples/questions.json \
  --history examples/answer_history.json \
  --n-questions 10 \
  --output reports/adaptive_quiz_session.json
```

The explainable active-learning engine estimates topic mastery with a Beta-Bernoulli update, measures uncertainty, aligns question difficulty with the learner’s level, avoids already-asked questions, and promotes topic diversity. It can support school knowledge competitions such as a “Haydi Bil Bakalım” practice flow without requiring an external LLM or paid API. The selection score is an educational heuristic and should complement teacher review and a verified question bank.

## 13. Audit an AI-ready quiz bank

```bash
python python/ai_quiz_quality_analyzer.py \
  --questions examples/questions.json \
  --threshold 0.8 \
  --output reports/quiz_quality_report.json
```

This analyzer uses TF-IDF cosine similarity to identify repeated or near-duplicate question prompts, then reports topic balance, valid difficulty statistics, duplicate IDs, missing metadata, short prompts, insufficient options, and out-of-range difficulty values. It is a transparent AI-assisted quality gate for competition question banks; it does not verify factual correctness, ambiguity, or curriculum alignment, so subject-matter review remains required.

## 14. Simulate an AI-assisted quiz tournament

```bash
python python/ai_quiz_tournament_simulator.py \
  --teams teams.json \
  --questions questions.json \
  --simulations 5000 \
  --seed 42 \
  --output reports/quiz_tournament_simulation.json
```

The Monte Carlo simulator estimates each team’s win probability, expected score, score variability, expected rank, tie rate, and competitive-balance score from topic mastery, question difficulty, and points. It is useful for stress-testing round design and spotting overly dominant or overly random contests; it is not a forecast of real student behavior.

## API and usage documentation

Detailed command-line arguments, output schemas, data contracts, drift thresholds, and examples for every Python script are available in [`docs/API.md`](docs/API.md).

## 15. SanayiEkonomiAI industrial financial intelligence MVP

The `feature/industrial-financial-intelligence` work adds an offline, explainable MVP for industrial-company analysis. It is organized into independent modules for debt and payment delays, factory break-even economics, cash-flow projection, descriptive sector benchmarking, weighted early warnings, and management insights. The MVP deliberately separates simulated data from reported data and does not require an external LLM or API key.

```bash
pip install -r requirements.txt
python python/sanayi_ekonomi_ai.py \
  --input data/simulated/sample_company.json \
  --output reports/industrial_financial_report.json
```

The report includes debt outstanding and overdue ratios, contribution margin and break-even volume, 30/60/90/180-day cash projections, sector averages, a low/medium/high/critical risk level, the top three rule-triggered risks, scenario values, and recommendations. Every report carries data provenance and explicit assumptions. The calculations are educational decision-support utilities—not accounting, audit, credit, investment, or legal advice.

See [`docs/industrial-financial-intelligence.md`](docs/industrial-financial-intelligence.md) for the JSON contract, module map, public-data integration boundaries, and production limitations.

## 16. Analyze everyday household budget pressure

The daily-life planner applies the same transparent risk-analysis approach to common household situations: rent and grocery pressure, recurring subscriptions, credit-card or consumer-loan payments, category budget overruns, monthly surplus, and emergency-fund runway.

```bash
python python/daily_life_budget_planner.py \
  --input data/simulated/daily_budget_sample.json \
  --output reports/daily_budget_report.json
```

It reports monthly income/outflow, savings rate, essential versus discretionary spending, recurring subscriptions, category overruns, emergency runway, rule-based risk level, and practical review suggestions. Amounts must be monthly and use the same currency. This is an educational budgeting aid, not personalized financial advice.

## 17. Categorize expenses and monitor unusual payments with AI-assisted heuristics

The expense categorizer uses transparent TF-IDF similarity against category prototypes to classify everyday transaction descriptions such as market shopping, rent, fuel, subscriptions, health, and dining. It returns a confidence score and marks low-confidence predictions for review.

```bash
python python/ai_expense_categorizer.py \
  --input data/simulated/daily_transactions_sample.json \
  --output reports/expense_categories.json
```

The transaction monitor is a complementary daily-finance utility. It detects recurring merchant payments and amount outliers using merchant-level history and calendar-gap heuristics.

```bash
python python/daily_transaction_monitor.py \
  --input data/simulated/daily_transactions_sample.json \
  --output reports/transaction_monitor.json
```

These tools are explainable screening aids, not fraud determinations. Review predictions against bank records before using them for budgeting, accounting, or reporting.

To visualize monthly category totals from the generated categorization report:

```bash
python python/visualize_expense_categories.py \
  --report reports/expense_categories.json \
  --output reports/monthly_expense_categories.png
```

The script creates a headless Matplotlib stacked bar chart grouped by `YYYY-MM` and predicted category.

## 18. Forecast and email the next-month budget

Use the generated monthly category report to produce a transparent next-month forecast with trend weighting, a volatility buffer, and savings-target recommendations:

```bash
python python/ai_monthly_budget_forecast.py \
  --report reports/expense_categories.json \
  --monthly-income 42000 \
  --savings-target 0.10 \
  --annual-inflation-rate 0.30 \
  --seasonality-indices '{"04":1.00,"12":1.20}' \
  --output reports/next_month_budget_forecast.json
```

The model converts the annual inflation assumption to a monthly compound factor and applies the next month’s `MM` seasonality index. The email utility attaches the category report, forecast JSON, and chart. It reads SMTP settings from protected environment variables and supports a safe dry run:

```bash
python python/send_monthly_expense_email.py \
  --report reports/expense_categories.json \
  --forecast reports/next_month_budget_forecast.json \
  --chart reports/monthly_expense_categories.png \
  --recipient owner@example.com \
  --dry-run
```

An installation template is provided at [`cron/monthly_expense_report.cron`](cron/monthly_expense_report.cron). It runs on the first day of each month at 08:00, uses `flock` to prevent overlap, and reads `ANNUAL_INFLATION_RATE` and JSON `SEASONALITY_INDICES` from a protected `.env` file. It must be adapted with absolute paths before installing via `crontab`. No email is sent during development or tests.

On a persistent Linux host, [`scripts/install_monthly_expense_cron.sh`](scripts/install_monthly_expense_cron.sh) validates the virtualenv and required environment variables before installing or replacing this job. The current Manus sandbox is not a durable scheduler, so the installer is not executed here.

For a lighter weekly snapshot, [`cron/weekly_expense_report.cron`](cron/weekly_expense_report.cron) runs every Monday at 08:00, performs the separate `daily_transaction_monitor.py` operation for amount anomalies and recurring payments, and writes isolated artifacts under `reports/weekly/`. Install it on a persistent host with [`scripts/install_weekly_expense_cron.sh`](scripts/install_weekly_expense_cron.sh); it uses a separate lock and log so it does not collide with the monthly forecast job.

An example monitor result is available at [`examples/transaction_monitor_sample.json`](examples/transaction_monitor_sample.json). The PR review is recorded in [`docs/code-review-pr-6.md`](docs/code-review-pr-6.md). The opt-in [`auto-merge.yml`](.github/workflows/auto-merge.yml) workflow enables squash auto-merge only when a same-repository PR targeting `main` is labeled `automerge`; GitHub branch protection and required CI checks still control when the merge actually happens.

To validate PR #6 locally, run [`scripts/test_pr6_local.sh`](scripts/test_pr6_local.sh) from the repository root. If the active Python environment is not the repository virtualenv, set `PYTHON_BIN=/absolute/path/to/python`; set `RUN_COVERAGE=1` to run the optional coverage pass.

The reusable `finance-automation-pr-validation` skill standardizes these checks across repositories; its local Manus installation is documented in the [skill usage guide](docs/finance-automation-pr-validation-guide.md). For a repository-independent run, use [`scripts/validate_finance_automation_repo.sh`](scripts/validate_finance_automation_repo.sh) with a target path:

```bash
PYTHON_BIN=/absolute/path/to/python \
  bash scripts/validate_finance_automation_repo.sh /absolute/path/to/other-repository
```

The skill’s [usage guide](docs/finance-automation-pr-validation-guide.md) documents local, CI, coverage, and cross-repository usage. The [`auto-merge.yml`](.github/workflows/auto-merge.yml) workflow is intentionally opt-in: add the `automerge` label only after review, and GitHub will enable squash auto-merge only after required CI and branch-protection checks pass.

For the initial bootstrap, merge a small workflow-only PR into the trusted default `main` branch, or have an already trusted maintainer add `.github/workflows/auto-merge.yml` to `main`. Then verify the workflow is loaded from `main`, preserve required approvals and status checks, and use the `automerge` label only after independent review. A PR cannot use a workflow that exists only in its own head branch to merge itself. The complete sequence is documented in [`docs/pr-6-integration-monitoring-summary.md`](docs/pr-6-integration-monitoring-summary.md).

## Automated test suite

Install development dependencies and run the complete suite:

```bash
pip install -r requirements-dev.txt
pytest
```

The tests cover label normalization, CSV/JSON loading, metric reports, drift calculations, audit charts, leakage-safe preprocessing, threshold analysis, feature engineering, model pipeline construction, reusable inference predictions, subgroup fairness diagnostics, CLI validation errors, single-class evaluation, unseen categories, constant/missing drift values, train/predict round trips, and cross-repository finance validation. Temporary files are created through pytest fixtures, so the suite does not modify repository data.

The repository contains core, edge-case, and subgroup-analysis tests. Run `pytest` to execute all tests.

### GitHub Actions CI/CD

The workflow in [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs automatically on every push to `main` and every pull request targeting `main`. It tests Python 3.10, 3.11, and 3.12, installs `requirements-dev.txt`, runs the complete pytest suite—including the daily-life planner—and generates:

- terminal coverage with missing lines,
- `coverage.xml` for machine-readable reporting, and
- an `htmlcov/` interactive report.

Coverage files are uploaded as GitHub Actions artifacts for 14 days under a separate artifact for each Python version. The same command can be run locally:

```bash
pytest --cov=python --cov=modules --cov=ai_engine --cov-branch --cov-report=term-missing --cov-report=xml --cov-report=html
```

For another team repository, copy and adapt the [example finance automation release pipeline](examples/ci/finance-automation-release.yml). It validates the code, creates an immutable tarball with a SHA-256 checksum, uploads the artifact, waits for approval in a protected `production` environment, and runs a post-deploy health check. It is stored under `examples/` and is not executed by this repository until explicitly copied into `.github/workflows/` and connected to the target team’s approved deployer.

The controlled production rollout and rollback checklist for PR #6 is documented in the [production release notes](docs/releases/PR-6-production-release-notes.md). The notes distinguish CI readiness from actual deployment and require environment approvals, OIDC or protected secrets, SMTP dry-run validation, and an immutable previous artifact for rollback.

To validate the example release workflow locally with [act](https://github.com/nektos/act), Docker must be running and `act` must be installed:

```bash
ACT_BIN=act bash scripts/validate_release_workflow_act.sh
```

This executes only the `validate` job; it does not deploy production. The example pipeline also includes an optional failure webhook alert and the reusable [`production_health_check.sh`](examples/monitoring/production_health_check.sh) script. For operators, the short [production rollback runbook](docs/runbooks/production-rollback.md) covers stop, checksum, redeploy, health check, cron re-enable, and incident recording steps.

The health check can write Prometheus textfile metrics with `METRICS_FILE=/var/lib/node_exporter/textfile_collector/finance_automation.prom`; sample [Prometheus scrape configuration](examples/monitoring/prometheus.yml), [alert rules](examples/monitoring/finance-automation-alerts.yml), and [Grafana dashboard](examples/monitoring/grafana-finance-automation-dashboard.json) are included. To rehearse rollback without touching production, run [`scripts/simulate_production_rollback.sh`](scripts/simulate_production_rollback.sh) in its default dry-run mode.

The [PR #6 integration suite](tests/test_pr6_integration.py) covers the dry-run rollback failure path, successful and failed health checks, Prometheus metric files, alert wiring, Grafana dashboard structure, and runbook/pipeline integration. It runs automatically through the existing CI pytest job.

The complete [PR #6 integration, monitoring and auto-merge summary](docs/pr-6-integration-monitoring-summary.md) documents the test layers, metric contract, Grafana panel recommendations, auto-merge safety model, and production rollback references. For a guarded manual merge path, run [`scripts/prepare_pr6_merge.sh`](scripts/prepare_pr6_merge.sh): it is dry-run by default and requires visible checks, an independent maintainer approval, and an explicit confirmation string before squashing. The workflow must first reach the default `main` branch; a PR cannot use a workflow that exists only in its own head branch to merge itself. The read-only [`simulate_pr6_maintainer_approval.py`](scripts/simulate_pr6_maintainer_approval.py) script evaluates a hypothetical independent approval without submitting a review or changing GitHub state.

To simulate Grafana/Prometheus alert states without network access, run [`scripts/simulate_monitoring_alerts.py`](scripts/simulate_monitoring_alerts.py). The complete 12-slide architecture walkthrough is available as a [presentation script](docs/finance-automation-architecture-presentation.md), including the reusable skill, release pipeline, rollback, monitoring, and auto-merge bootstrap sequence. The detailed slide-by-slide critique and go/no-go checklist are in the [architecture presentation review](docs/finance-automation-architecture-review.md).

The full field-level explanation and content snapshot for the PR #6 maintainer approval dry-run JSON, together with the Python 3.10 regression scenarios in [`tests/test_python_compatibility.py`](tests/test_python_compatibility.py), is available in the [dry-run and compatibility test details](docs/pr-6-dry-run-and-python-compatibility-details.md).

Production artifact security, checksum and protected-environment policy, categorical conversion performance analysis, and the approval-gated `main` bootstrap workflow are documented in [PR #6 production readiness and bootstrap](docs/pr-6-production-readiness-and-bootstrap.md). A non-active workflow template is available at [`examples/ci/auto-merge-bootstrap.yml`](examples/ci/auto-merge-bootstrap.yml); it must reach `.github/workflows/auto-merge.yml` through a separately reviewed bootstrap change on `main`.

The guarded [`configure_pr6_branch_protection.sh`](scripts/configure_pr6_branch_protection.sh) script prints the required checks and review rules by default; set `APPLY_BRANCH_PROTECTION=1` only from an explicitly authorized maintainer session after reviewing its payload. The [categorical benchmark guide](docs/categorical-benchmark-guide.md) explains the `pytest-benchmark` profiles and metrics, and the [production environment and secrets guide](docs/production-environment-and-secrets.md) covers protected reviewers, OIDC, environment variables, secrets, and post-setup verification.

To create a visual interpretation from a `pytest-benchmark --benchmark-json` file, run [`scripts/analyze_categorical_benchmark.py`](scripts/analyze_categorical_benchmark.py); it writes a PNG chart and Markdown analysis under `reports/categorical-benchmark/`. The example AWS OIDC release workflow is [`examples/ci/aws-oidc-release.yml`](examples/ci/aws-oidc-release.yml), with its IAM trust and environment setup documented in the [AWS OIDC release guide](docs/aws-oidc-release-guide.md).

The sample skill invocation contract is [`finance-automation-pr-validation-invocation.json`](examples/skill/finance-automation-pr-validation-invocation.json). High-cardinality categorical memory recommendations, including sparse `float32` encoder settings, are in [categorical sparse memory optimization](docs/categorical-sparse-memory-optimization.md). The example [Finance Skill Dry-Run Validation workflow](examples/ci/finance-skill-dry-run-validation.yml) runs the read-only validator in CI after the team’s approved skill provisioning step.

The field-by-field explanation of the skill references, invocation payload, `loan_prediction_error_analysis.py` and inference encoder changes, CI workflow steps, and generated validation artifact is in [finance skill, sparse encoder and CI details](docs/finance-skill-invocation-encoder-ci-details.md).

## Reproducibility and responsible use

All examples use fixed random seeds where supported. Cross-validation is used for model comparison, but the final competition score can differ from local validation because the evaluation labels are hidden. This project is for educational and research use; predictions should not be used as the sole basis for real lending or credit decisions. Review fairness, data quality, and applicable regulations before any real-world deployment.

## License

Unless a separate license is added, the code is provided for educational use in this repository. Review the competition's dataset and usage terms before redistributing data or submitting results.


The measured [e6de22f CI and sparse memory report](docs/e6de22f-ci-and-memory-report.md) records the successful Python 3.10/3.11/3.12 run, the validation artifact schema, and the high-cardinality dense-versus-sparse result. The reproducible benchmark is [`scripts/benchmark_sparse_memory.py`](scripts/benchmark_sparse_memory.py), and its generated result is [`reports/categorical-benchmark/sparse-memory-comparison.json`](reports/categorical-benchmark/sparse-memory-comparison.json). The committed read-only validation artifact is [`reports/finance-skill-validation-report.json`](reports/finance-skill-validation-report.json).

The [sparse memory analysis and CI review](docs/sparse-memory-analysis-and-ci-review.md) reads the benchmark JSON field by field, states which optimizations actually reduce memory, and checks the CI report against `.github/workflows/ci.yml`. The benchmark is now a CI quality gate: [`check_sparse_memory_budget.py`](scripts/check_sparse_memory_budget.py) validates the JSON contract and enforces a `100x` reduction budget, and [`.github/workflows/sparse-memory-benchmark.yml`](.github/workflows/sparse-memory-benchmark.yml) runs it on pull requests, pushes to `main`, and manual dispatches.
