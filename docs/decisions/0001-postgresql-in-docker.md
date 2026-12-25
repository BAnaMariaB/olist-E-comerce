# 0001: PostgreSQL in Docker as the warehouse

**Status:** accepted, 2026-12-25

## Context
The project handles about 100,000 orders. A reviewer must be able to rebuild it for free, with one command. Later steps need several BI tools connected at once, query plans, and row-level security.

## Decision
Use PostgreSQL 17 in Docker Compose. The port is open to the local computer only.

## Rejected
- **DuckDB:** faster to set up and quick on analytical queries, but it runs inside one process and has no database roles or row-level security, which workstream G needs.
- **BigQuery or another cloud warehouse:** common in job ads, but a reviewer would need an account and possibly a billing card, and results would depend on a service outside the repo.

## Consequences
- Anyone with Docker can rebuild the project.
- Cloud BI tools cannot reach the database directly. See [0004](0004-google-data-studio.md).
- The project does not show experience with a cloud warehouse, and the README should say so.
