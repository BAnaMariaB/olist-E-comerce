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

Dashboards must show these figures when no filter is applied.

| KPI | Value | Base |
|---|---|---|
| Revenue (GMV) | BRL 15,735,527.03 | 112,101 items |
| Orders | 98,202 | |
| Average order value | BRL 160.24 | 98,202 orders |
| Late-delivery rate | 8.11% | 7,826 of 96,470 delivered orders |
| Delivery time | 12.56 days on average | 96,470 delivered orders |
| Average review score | 4.09 | 98,673 orders with a review |
| Repeat-purchase rate | 3.04% | 2,887 of 94,986 customers |
| Freight ratio | 0.32 on average per item | 112,650 items |
| Cancellation rate | 1.24% | 1,234 of 99,441 orders |

The freight ratio is an average of item ratios, as the KPI is defined. Total freight divided by total price is 0.17: cheap items weigh as much as expensive ones in the first figure.

## Tests

`dbt build` runs 122 tests: 117 on the data and 5 on the logic, using small made-up rows. 119 pass and 3 give a warning.

| Warning | Orders | Why it is accepted |
|---|---|---|
| `warn_carrier_date_out_of_order` | 188 | The source has the carrier date before the purchase or after the delivery. The two delivery legs stay empty |
| `warn_delivered_without_delivery_date` | 8 | The source has no delivery date. Left out of delivery time and the late rate |
| `warn_counted_order_without_items` | 3 | The source has no items. Counted as orders, with no revenue |

To check that the tests can fail, three errors were put into copies of the project:

| Error introduced | Tests that failed |
|---|---|
| `approved` removed from the revenue statuses | Revenue against raw, order flags |
| Payments joined without summing them per order first | Revenue against raw, row counts, unique `order_id`, order revenue unit test |
| Late flag applied to canceled orders | Order flags |
