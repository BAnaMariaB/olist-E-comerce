# 0021: No Kafka, no Spark, no streaming

**Status:** accepted, 2026-12-25

## Context
These tools appear in many data job offers, and leaving them out needs a reason as much as adding them would.

## Decision
The project stays with PostgreSQL, dbt and Python.

## Rejected
- **Spark:** it spreads work that does not fit on one computer. A full build of these 99,441 orders takes less than a minute on one.
- **Kafka and streaming:** they matter when a decision must follow an event within seconds. The dashboards here support monthly decisions, and the data arrives in monthly batches.
- **Airflow, for now:** `make replay` runs the monthly steps in order and stops at the first failure. A scheduler becomes useful when runs must start on their own or be retried.

## Consequences
- The project does not show experience with these tools.
- Much more data, or a need for fresh figures during the day, would reopen this decision.
