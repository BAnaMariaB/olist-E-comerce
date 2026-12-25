# 0002: Raw tables hold text and are loaded in replaceable batches

**Status:** accepted, 2026-12-25

## Context
The base tier loads one static export. The advanced tier replays it month by month, so the raw layer must already accept several batches, and running a load twice must not duplicate rows.

## Decision
- One raw table per file, with the source column names unchanged, typos included.
- Every source column is `text`. Casting happens in staging.
- Each row carries `_batch_id` and `_loaded_at`.
- A load deletes the rows of its own `_batch_id`, then inserts. All nine files share one transaction.
- The loader stops if a header differs from the expected columns, or if the rows loaded differ from the rows counted in the file by a separate parser.

## Rejected
- **Typed raw tables:** one bad value would block the load, and type choices would be split between Python and dbt. Text also keeps leading zeros in zip codes.
- **pandas `to_sql`:** it guesses types, which drops those zeros, and it is slower than `COPY`.
- **Truncate and reload:** simpler, but it would erase the earlier months during the replay.
- **dbt seeds:** meant for small reference tables, not for the million or so geolocation rows.

## Consequences
- Staging must cast every column that is not text.
- An empty field becomes null, so an empty string and a missing value cannot be told apart.
