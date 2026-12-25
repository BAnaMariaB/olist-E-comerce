# Data validation

Run on 2026-12-25 on the full Kaggle export (version 2 of the dataset). `make build` repeats every check below except the KPI table.

## Row counts

| Table | Raw rows | Rows in the mart |
|---|---|---|
| Orders | 99,441 | 99,441 in `fct_orders` |
| Order items | 112,650 | 112,650 in `fct_order_items` |
| Products | 32,951 | 32,951 in `dim_product` |
| Sellers | 3,095 | 3,095 in `dim_seller` |
| People (`customer_unique_id`) | 96,096 | 96,096 in `dim_customer` |

## Revenue

| Source | Revenue, BRL |
|---|---|
| Raw `order_items`, same status filter | 15,735,527.03 |
| `fct_order_items` | 15,735,527.03 |
| `fct_orders` | 15,735,527.03 |

Checked by `dbt/tests/revenue_matches_raw.sql`. The raw side has its own copy of the status list, so a mistake in the models shows up as a difference.

## KPI values, whole period

Dashboards must show these figures when no filter is applied. [dashboard_check.md](dashboard_check.md) compares them.

| KPI | Value | Base |
|---|---|---|
| Revenue (GMV) | BRL 15,735,527.03 | 112,101 items |
| Orders | 98,202 | |
| Average order value | BRL 160.24 | 98,202 orders |
| Late-delivery rate | 6.77% | 6,534 of 96,470 delivered orders |
| Delivery time | 12.56 days on average | 96,470 delivered orders |
| Average review score | 4.09 | 98,673 orders with a review |
| Repeat-purchase rate | 3.04% | 2,887 of 94,986 customers |
| Freight ratio | 0.32 on average per item | 112,650 items |
| Cancellation rate | 1.24% | 1,234 of 99,441 orders |

The freight ratio is an average of item ratios, as the KPI is defined. Total freight divided by total price is 0.17: cheap items weigh as much as expensive ones in the first figure.

## Synthetic CRM data

| Table | Raw rows | Rows in the mart |
|---|---|---|
| Accounts | 3,095 | 3,095 current versions in `dim_account` |
| Contacts | 96,096 | 96,096 in `dim_customer` |
| Campaigns | 18 | 18 in `dim_campaign` |
| Campaign touches | 144,185 | 144,185 in `fct_campaign_touches` |
| Support tickets | 7,270 | 7,270 in `fct_support_tickets` |
| Seller deals | 2,183 | 2,183 in `fct_opportunities` |

## Tests

`dbt build` runs 316 tests: 300 on the data and 16 on the logic, using small made-up rows. 312 pass and 4 give a warning. The `TOTAL=367` that dbt prints also counts the 44 tables, views, seeds and snapshot it builds, one setup step for the access rules, and the 6 dashboards it knows about.

A test that finds broken logic stops the build. A test that finds a known oddity of the source only warns:

| Warning | Orders | Why it is accepted |
|---|---|---|
| `warn_payments_differ_from_items` | 260 | The customer paid more or less than price plus freight, mostly in installments. [Explained here](kpi_reconciliation.md#2-items-or-payments-which-revenue-is-right) |
| `warn_carrier_date_out_of_order` | 188 | The source has the carrier date before the purchase or after the delivery. The two delivery legs stay empty |
| `warn_delivered_without_delivery_date` | 8 | The source has no delivery date. Left out of delivery time and the late rate |
| `warn_counted_order_without_items` | 3 | The source has no items. Counted as orders, with no revenue |

Each KPI rule has a unit test on its difficult cases:

| KPI | Unit test | Difficult cases |
|---|---|---|
| Revenue, orders | `order_flags_follow_status_and_dates`, `order_revenue_and_delivery_days`, `freight_ratio_and_item_revenue` | All eight statuses, orders without items |
| Average order value | The same three: it is revenue divided by orders | |
| Late-delivery rate | `order_flags_follow_status_and_dates` | Delivered during the promised day, one minute after it, without a date, canceled but dated |
| Delivery time | `order_revenue_and_delivery_days` | A missing date never becomes zero days |
| Average review score | `latest_review_wins_and_ties_go_to_the_later_answer` | Several reviews, two on the same day |
| Repeat-purchase rate | `repeat_customers_need_two_counted_orders`, `canceled_orders_are_not_purchases` | A second order that was canceled |
| Freight ratio | `freight_ratio_and_item_revenue` | A price of zero |
| Cancellation rate | `order_flags_follow_status_and_dates` | `unavailable` counts, `created` does not |

**Can the tests fail?** `make prove` breaks the project on purpose and checks that every one of the 316 tests reacts: [test_proof.md](test_proof.md). [test_failure.md](test_failure.md) follows one mistake from start to finish.

**Do the numbers hold when data changes?** `make replay` loads the same data in 26 monthly batches and compares the result with a full rebuild: [replay_check.md](replay_check.md).

**Left out on purpose:** freshness tests. They check that new data keeps arriving, and this export has not changed since 2021, so they would always fail or have to be set never to.
