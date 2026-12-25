# 0015: Business rules live in the marts, and the marts are a contract

**Status:** accepted, 2026-12-25

## Context
Two tools show the same KPIs. When teams report different figures for one KPI, the usual cause is a rule hidden in a dashboard.

## Decision
- The marts give ready-made amounts and 0/1 columns. Metabase and Power BI only sum, count, average and divide them.
- The columns and types of every mart are a dbt contract. Renaming one or changing its type stops the build.
- Every dashboard is declared in `dbt/models/exposures.yml`, with the marts it reads.
- `tests/test_metrics.py` checks all of this on every pull request.

## Rejected
- **Rules in each tool, with a review now and then:** the tools drift apart between reviews.
- **A separate metrics tool:** the dbt Semantic Layer needs a paid dbt platform plan to serve BI tools, and two dashboards do not need one more service.
- **Contracts on staging and intermediate models too:** nothing outside dbt reads them, so they can change freely.

## Consequences
- A new KPI needs a column in a mart first, even when a formula in the dashboard would be quicker.
- Contracts store ratios with 8 decimals and amounts with 2.
