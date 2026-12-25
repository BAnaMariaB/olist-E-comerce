# 0017: Account history comes from a dbt snapshot

**Status:** accepted, 2026-12-25

## Context
The CRM delivers all seller accounts every month in their current state. To know who managed an account at the time of a sale, the earlier states must be kept.

## Decision
- A dbt snapshot runs after each load and before the facts. It uses the `timestamp` strategy on `updated_at`, the simulated date of the last change.
- `dim_account` reads it as a Type 2 dimension: one row per version, with `valid_from`, `valid_to` and `is_current`. The first version starts on the onboarding date, before the first sale.
- `fct_order_items` stores the key of the version valid at the moment of the purchase.

## Rejected
- **The `check` strategy:** without an `updated_at`, dbt dates each version with the moment it runs. Every version would start in 2026, and no order from 2017 would find one.
- **Rebuilding the history from the monthly extracts in `raw`:** it works, because raw keeps every extract, and it could be repeated at any time. But it means writing and testing by hand the comparison that a snapshot already does. It remains the way back if the snapshot is ever lost.
- **Keeping only the current owner:** past sales would move to the new manager at each change.

## Consequences
- The snapshot is the only table that dbt cannot rebuild. `--full-refresh` leaves it alone, and it must never be dropped to repair something.
- It only notices a change when `updated_at` moves forward. `crm_current_accounts_match_the_latest_extract` fails if a change came without a new date.
- Two changes between two extracts would be seen as one. The generator changes accounts once a month, so none is lost here.
- `make build` loads a single extract, so it gives each account one version. The history exists only after `make replay`.
