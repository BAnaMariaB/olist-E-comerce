# 0010: Metabase dashboards are built by a script

**Status:** accepted, 2026-12-25

## Context
Dashboards made by hand live inside Metabase, where they cannot be reviewed or rebuilt on another computer.

## Decision
`metabase/dashboards.py` describes the dashboards, and `make dashboards` creates or updates them through the Metabase API. Charts only sum, count, average and divide mart columns. Metabase keeps its own data in a file on a Docker volume.

## Rejected
- **Building by hand and saving screenshots:** quicker at first, but a reviewer could not open the dashboards.
- **Metabase's own export:** as far as I know, its serialization feature needs a paid plan.
- **A Postgres database for Metabase's own data:** what Metabase recommends for real use. Here everything can be rebuilt by the script, so the extra database brings nothing.

## Consequences
- Edits made in Metabase to these dashboards are lost at the next `make dashboards`. Copy a dashboard to experiment.
- The script depends on the Metabase API, so the version is fixed in `docker-compose.yml`. Test the script when changing it.
