# SQL showcase

Ten PostgreSQL queries on the Olist data, each answering one business question. The comments in each file explain the choices that are easy to get wrong.

They read the tables that dbt builds. Run `make build` once, then run any query from the project folder:

```
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < sql_showcase/01_join_fan_out.sql
```

| # | Question | Technique | Answer |
|---|---|---|---|
| [1](01_join_fan_out.sql) | Do customers pay what the items cost? | CTEs, aggregating before a join | Yes, in total: BRL 15.738 million paid for BRL 15.736 million of items and freight. A direct join would report 20.156 million paid |
| [2](02_latest_review_by_delay.sql) | How does the review score change with the delay? | `ROW_NUMBER` to remove duplicates, `CASE`, window over an aggregate | 4.29 before the promised day, 3.29 when 1 to 3 days late, 1.70 after more than a week |
| [3](03_monthly_revenue_trend.sql) | How does revenue move over time? | Calendar table, `LAG`, running total, moving average | August 2018 is 51% above August 2017, but the monthly level has been flat since early 2018 |
| [4](04_cohort_retention.sql) | How many new customers come back? | Cohorts, `COUNT(DISTINCT) FILTER` | Between 1.4% and 2.3% of each cohort buys again in months 1 to 6 |
| [5](05_time_to_second_order.sql) | How long do they take to come back? | `LEAD`, percentiles, intervals | Half within 28 days, and 31% within 24 hours. The average, 81 days, is misleading |
| [6](06_top_sellers_per_category.sql) | Who leads the largest categories? | Top N per group, `RANK`, `DENSE_RANK` | Watches and gifts depends on three sellers for 46% of its revenue; health and beauty for 17% |
| [7](07_revenue_concentration.sql) | How concentrated is revenue? | Cumulative share, `ROWS` frame, non-equi join | 558 of 3,053 sellers (18%) bring in 80% |
| [8](08_late_delivery_streaks.sql) | When did late deliveries stay high? | Gaps and islands | Two runs: 3 weeks from 20 November 2017 (14.7% late) and 7 weeks from 12 February 2018 (18.4%) |
| [9](09_sellers_who_left.sql) | Which sellers stopped selling? | Anti-join with `NOT EXISTS`, `ROLLUP` | 430 of the 1,370 sellers active in early 2018 sold nothing from June to August. They were mostly small: 11% of revenue |
| [10](10_categories_bought_together.sql) | Which categories go together? | Self-join, lift | Bed and bath with home comfort: 3.2 times more often than chance. Only 726 orders mix categories, so this is a hint, not a plan |

## Questions an interviewer may ask

1. **How do you notice a fan-out?** Compare the row count before and after the join, or a total with a known figure. Here the dbt tests compare revenue with the raw file.
2. **`ROW_NUMBER` or `DISTINCT ON`?** Same result here. `DISTINCT ON` is shorter but exists only in PostgreSQL and a few other databases, so the showcase uses the portable form.
3. **Why not `LAG` on the orders alone?** `LAG` counts rows. A month without orders would have no row, and "12 rows ago" would no longer be the same month last year.
4. **Why are some cells empty and not zero?** Those months are not over in the data. Zero would mean that nobody came back.
5. **Is the median of 28 days reliable?** It covers only people who did come back before the data ends, so the true figure is probably longer.
6. **`RANK`, `DENSE_RANK` or `ROW_NUMBER`?** After a tie for first place, the next row gets 3, 2 or 2. `ROW_NUMBER` also breaks the tie itself.
7. **`ROWS` or `RANGE`?** `RANGE`, the default with `ORDER BY`, adds all rows with the same value at once. `ROWS` adds them one by one.
8. **Why does subtracting the row number work?** Within an unbroken run the date and the row number grow at the same pace, so the difference stays constant.
9. **Why not `NOT IN`?** One `NULL` in its subquery and it returns no rows. `NOT EXISTS` does not have this problem.
10. **Why is the base only mixed orders?** Most orders hold one item. Measured on all orders, almost every pair looks unlinked, only because baskets are small.

## How the results were checked

Run on 25 December 2026 on the full dataset. The figures were recomputed from the raw CSV files in Python, without SQL and without the dbt tables, and they matched (for queries 3 and 4, on a sample of months).

No query uses the synthetic CRM data or the "revenue at risk" definition. The queries behind the ten questions of the project are in [dbt/analyses](../dbt/analyses).
