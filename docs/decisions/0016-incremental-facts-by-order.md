# 0016: Both facts are updated by whole order

**Status:** accepted, 2026-12-25

## Context
In the monthly replay an order changes after it was first loaded: it is shipped, delivered, reviewed. Both fact tables copy facts about the whole order, so a change must reach every row of that order.

## Decision
- `fct_orders` and `fct_order_items` are incremental, with dbt's `delete+insert` strategy and `order_id` as the key of both.
- Each run recalculates every order with an order, payment or review row in the batch. All its rows are deleted and inserted again.
- The batch is named explicitly (`batch_id`), so any month can be run again. Without it, dbt takes the latest batch.
- A changed column stops the run (`on_schema_change: fail`). `make model` rebuilds the facts in full, so it is the way to apply a change to the SQL.
- `make replay` compares the result with a full rebuild, row by row and in both directions.

## Rejected
- **`merge` on the item key:** it updates rows one by one, so an item removed from an order would stay in the fact.
- **`append`:** every change would leave the old row beside the new one.
- **`microbatch`:** it replaces periods of time. A delivery in March changes an order from January, so each run would have to reprocess all the months in which an order can still change.
- **Selecting rows by load time:** running an old month again would then look like new data.
- **Incremental models everywhere:** the other tables rebuild in seconds, and each incremental one needs its own proof.

## Consequences
- A new source for these facts must also be added to `only_changed_orders`, or its late rows are ignored. The comparison with a full rebuild catches this.
- At this volume a full rebuild is faster than the replay. The gain is correctness under change, not speed.
