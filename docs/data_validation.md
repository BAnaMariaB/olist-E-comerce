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
| Accounts | 3,095 | 3,095 in `dim_account` |
| Contacts | 96,096 | 96,096 in `dim_customer` |
| Campaigns | 18 | 18 in `dim_campaign` |
| Campaign touches | 144,185 | 144,185 in `fct_campaign_touches` |
| Support tickets | 7,270 | 7,270 in `fct_support_tickets` |
| Seller deals | 2,183 | 2,183 in `fct_opportunities` |

## Tests

`dbt build` runs 283 tests: 274 on the data and 9 on the logic, using small made-up rows. 280 pass and 3 give a warning. The `TOTAL=323` that dbt prints also counts the 40 tables, views and seed it builds.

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

Four errors were also put into the raw CRM data, one row each. Each one was caught by the test written for it:

| Error introduced | Test that failed |
|---|---|
| A touch marked as converted without a purchase | `crm_conversions_are_real_purchases` |
| Consent removed from a contact who received campaigns | `crm_touches_need_consent_and_a_first_purchase` |
| A ticket opened before its order | `crm_tickets_follow_their_order` |
| An inactive seller with an open deal | `crm_open_deals_need_an_active_seller` |
