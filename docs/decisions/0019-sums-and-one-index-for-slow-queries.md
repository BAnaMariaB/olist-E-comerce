# 0019: Two changes for the slow queries, and no more

**Status:** accepted, 2026-12-25

## Context
The slowest dashboard queries take about 40 milliseconds. Nobody would notice a faster one, so a change must be simple to be worth keeping. The measurements are in [performance.md](../performance.md).

## Decision
- The marts stay tables.
- `fct_category_orders` also holds the number of items and the sum of their freight ratios. The three freight charts read it instead of joining 112,650 items to the products.
- `fct_orders` has one index, with every column that the monthly charts and KPI tiles use.

## Rejected
- **Marts as views:** nothing to build, but the dashboards become dozens of times slower.
- **An index on the purchase date alone:** PostgreSQL ignored it. The charts need nearly every order, so finding them faster does not help.
- **An index for the freight chart by state:** the fastest option for that chart today. It serves one chart, and on ten times the data it was no faster than reading the sums.
- **A summary table per chart:** faster still, but each one is another place where a KPI could differ.

## Consequences
- The freight ratio is now a sum divided by a count in Metabase. The result is the same to eight decimals.
- A new column in a monthly chart must be added to the index, or that chart reads the whole table again. It stays correct.
