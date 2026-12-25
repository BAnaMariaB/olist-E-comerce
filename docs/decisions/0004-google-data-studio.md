# 0004: Google Data Studio reads exported mart tables

**Status:** proposed, 2026-12-25. To confirm before the first Data Studio page is built.

## Context
Google Data Studio (formerly Looker Studio) joins Metabase (main) and Power BI (one dashboard). It runs on Google's servers, and the warehouse runs on a laptop. Its PostgreSQL connector needs [the database opened to Google's IP addresses](https://docs.cloud.google.com/looker/docs/studio/connect-to-postgresql?authuser=4). That page also lists tested versions only up to PostgreSQL 14, and a limit of 150,000 rows per query.

## Proposed decision
Export the mart tables that the page needs to CSV and [upload them to Data Studio](https://docs.cloud.google.com/data-studio/upload-csv-files?no_redirect=true). The limit is 100 MB per dataset. The 0/1 flag columns travel with the export, so Data Studio only sums, counts and divides, like the other tools.

## Rejected
- **Opening the laptop's Postgres to the internet:** a security risk, and the dashboard would stop whenever the laptop is off.
- **BigQuery as a copy of the marts:** a more realistic cloud setup, but it adds an account, a load step and a second place where numbers can drift. Worth reopening if showing BigQuery on a CV becomes a goal.
- **A hosted Postgres:** connects directly, but it needs an outside service that must stay online.

## Consequences
- The page is a snapshot and shows its export date.
- A new upload is appended to the old one, not merged, so the previous file must be deleted first or rows are counted twice.
