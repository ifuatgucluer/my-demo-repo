# SanayiEkonomiAI MVP

## Scope

This branch adds a deterministic, explainable MVP for industrial financial analysis. It is intentionally independent from external APIs and LLMs so sample analyses can run offline and be tested in CI.

## Modules

- `modules/debt_analysis`: outstanding, overdue, collection-delay, and short-term liquidity metrics.
- `modules/break_even`: contribution margin, break-even volume, safety margin, capacity utilization, and sensitivity.
- `modules/cash_flow`: historical average net flow plus scheduled future transactions for 30/60/90/180-day projections.
- `modules/sector_analysis`: unweighted descriptive averages by sector.
- `modules/early_warning`: weighted threshold rules with low/medium/high/critical levels.
- `ai_engine`: transparent summaries, top risks, scenarios, and actions. It is not a black-box model.

## Data contract

The CLI accepts a JSON object with `company`, `as_of`, `starting_cash`, `obligations`, `transactions`, `break_even`, `sector_records`, and optional `data_provenance`. The included `data/simulated/sample_company.json` is synthetic and must not be presented as official economic data.

## Data provenance

Production adapters should preserve source name, source URL or dataset identifier, retrieval date, reporting period, currency, and whether the record is reported, estimated, or simulated. Candidate public sources include TÜİK, TCMB EVDS, BDDK, KOSGEB, the Ministry of Industry and Technology, TOBB, and published sector reports. The MVP does not claim to have fetched or validated those sources.

## Limitations

The calculations do not replace accounting review, audit, credit assessment, tax advice, or investment advice. Forecasts inherit the supplied transaction history and assumptions. Currency, inflation, seasonality, tax, working-capital timing, and accounting policy effects need domain-specific treatment before production use.
