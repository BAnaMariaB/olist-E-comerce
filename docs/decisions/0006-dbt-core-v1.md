# 0006: dbt Core v1, not v2

**Status:** accepted, 2026-12-25

## Context
dbt v2 is out and is the default for new installations. The warehouse is PostgreSQL.

## Decision
Use dbt Core 1.12 with `dbt-postgres` 1.11, pinned in `pyproject.toml`.

## Rejected
- **dbt v2:** its [upgrade guide](https://docs.getdbt.com/docs/dbt-versions/core-upgrade/upgrading-to-fusion?version=1.11) does not list PostgreSQL among the supported databases.
- **Changing the warehouse to suit v2:** DuckDB is supported, but it lacks the roles and row-level security that workstream G needs. See [0001](0001-postgresql-in-docker.md).

## Consequences
- dbt prints a notice about v2 on some commands. It can be ignored.
- Revisit when v2 supports PostgreSQL.
