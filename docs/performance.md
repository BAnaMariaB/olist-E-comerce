# Performance note

The dashboards were already fast: the slowest query took about 55 milliseconds, on 99,441 orders. **The gains below are a few milliseconds, which nobody will notice.** The point is the method: measure, change one thing, measure again, and keep only what the numbers support.

```
make performance
```

This repeats every measurement and writes [performance_check.md](performance_check.md), with the query plans. Times depend on the computer, so expect other milliseconds and the same ranking.

## What I changed

All 53 dashboard queries were timed first. They split into a few groups that read the same table in the same way, so I took one from each of the three slowest groups.

| Query | Before | After | Pages read | Change |
|---|---|---|---|---|
| Freight in the 20 categories with the most items | 55.6 ms | 36.4 ms | 5,629 to 2,527 | Rewritten to read sums from `fct_category_orders` |
| Revenue per month | 43.3 ms | 37.8 ms | 3,880 to 700 | Index on `fct_orders` |
| Freight ratio by state | 38.4 ms | 32.6 ms | 4,158 to 2,527 | Same rewrite as the first |

A page is 8 kB. Each time is the median of 21 runs.

**The rewrite.** The freight charts joined 112,650 items to 32,951 products to find each item's category. `fct_category_orders` already has one row per order and category, so it now also holds the number of items and the sum of their freight ratios. The join disappears, and the results are the same to eight decimals.

**The index.** `fct_orders` has 33 columns, and a monthly chart needs two or three of them. The index holds the seven columns that the monthly charts and KPI tiles use, so PostgreSQL reads the index and never opens the table. It takes 4.7 MB, against 30 MB for the table.

It is the only index in the project. It serves *Revenue*, *Orders*, *Average order value*, *Average review score* and *Late-delivery rate*, as tiles and per month. It also holds the delivery state, so it keeps working when a state filter or a [regional access rule](security.md) applies.

## What did not help

- **An index on the purchase date alone.** PostgreSQL ignored it. The monthly charts use nearly every order, and an index only helps to find a few rows among many.
- **An index for *Freight ratio by state*.** It was the fastest option for that chart, 22.6 ms against 32.6 ms for the rewrite. I left it out: it serves one chart, the rewrite was needed anyway, and on ten times the data it was slower than the rewrite.

## Tables or views?

| | Tables | Views |
|---|---|---|
| Build all 17 marts | 13.9 s | under 0.1 s |
| Run the 53 dashboard queries once | 1.0 s | 70.4 s |
| Slowest query | 38 ms | 3.5 s |

**The marts stay tables.** Opening the dashboards once already costs more with views than building the tables does. Staging and intermediate stay views, because only dbt reads them.

## With ten times the data

This is a scale test: every order was copied ten times.

| Query | Before | After |
|---|---|---|
| Freight in the 20 categories with the most items | 258 ms | 141 ms |
| Revenue per month | 255 ms | 217 ms |
| Freight ratio by state | 155 ms | 132 ms |

The rewrite gains most, because the join grows with the data. All of these stay well under a second, so a larger Olist would not need another database yet.

## What row-level security costs

Nothing measurable. *Revenue per month* for the South region takes 21.8 ms as the South team, and 26.2 ms as the owner with the same filter written in the query.

## Limits

- **All the data fits in memory.** On a server that reads from disk, reading fewer pages would matter more than it does here.
- **An index makes each build slightly slower.** In the monthly replay it is also updated with every batch.
- **The index only pays off once PostgreSQL has tidied the new table**, which it does by itself about a minute after a build. Until then the charts take as long as before.
- **On the large copies, the page counts of the index scans look high.** PostgreSQL counts each visit to the small map that tells it which pages it can skip.
