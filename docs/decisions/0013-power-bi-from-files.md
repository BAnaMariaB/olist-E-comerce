# 0013: Power BI reads exported files, not the database

**Status:** accepted, 2026-12-25

## Context
Power BI Desktop runs on a Windows computer. Postgres runs on a Mac and accepts connections from that Mac only.

## Decision
`powerbi/export.py` writes the columns the page needs to six Parquet files, which Power BI imports. All rules stay in the dbt models: the measures only sum, count, average and divide.

## Rejected
- **Opening Postgres to the home network:** the project's password is public in `.env.example`, and the database would only be reachable while the Mac is on.
- **CSV files:** they carry no column types. On a computer with French settings, Power BI can misread `160.24` or a date.
- **A hosted database:** one more service to maintain for a single page.

## Consequences
- The report shows the data as it was at the last export.
- `check.dax` compares 24 values in Power BI with reference SQL on the staging views.
- The regional access rules of PostgreSQL do not reach a copy. The file needs its own role: see [0020](0020-access-rules-in-the-database.md).
