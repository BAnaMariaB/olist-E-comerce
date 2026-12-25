# Proof that the tests can fail

Written by `make prove`, on throwaway copies of a small made-up dataset. It stops with an error if one test was never seen failing.

- **20 tests on business rules and 16 unit tests:** each one failed at least once below, or gives a warning on oddities put in the dataset on purpose.
- **280 column tests** (16 accepted_values, 180 not_null, 39 relationships, 45 unique): each one passed on a good copy of its table, then failed after one value was made wrong.

## Mistakes put in on purpose

| Mistake | Where | Caught by | Other rule or unit tests that also failed |
|---|---|---|---|
| `approved` is left out of the revenue statuses | `int_orders.sql` | `order_flags_follow_status_and_dates`, `revenue_matches_raw` | 2 |
| Late compares times instead of days | `int_orders.sql` | `order_flags_follow_status_and_dates` |  |
| The delivery days of an undelivered order become 0 | `fct_orders.sql` | `order_revenue_and_delivery_days` |  |
| The first review is kept instead of the latest | `int_order_latest_review.sql` | `latest_review_wins_and_ties_go_to_the_later_answer` |  |
| A score of 3 counts as a bad experience | `fct_orders.sql` | `at_risk_needs_a_counted_order_and_a_bad_experience` |  |
| Canceled orders count as purchases | `int_customer_purchases.sql` | `canceled_orders_are_not_purchases` |  |
| One order is enough to be a repeat customer | `dim_customer.sql` | `repeat_customers_need_two_counted_orders` |  |
| The freight ratio divides by price plus freight | `fct_order_items.sql` | `freight_ratio_and_item_revenue` |  |
| Payments are joined without adding them up per order | `int_order_payment_totals.sql` | `each_order_has_one_payment_row`, `joins_keep_every_row`, `revenue_matches_raw` |  |
| Only the largest payment of an order is kept | `int_order_payment_totals.sql` | `each_order_has_one_payment_row`, `payments_match_raw` |  |
| Only the dearest item of an order is kept | `int_order_item_totals.sql` | `order_revenue_matches_its_items`, `revenue_matches_raw` | 1 |
| The geolocation file is joined without removing its repeated zip codes | `int_zip_places.sql` | `each_zip_prefix_has_one_place`, `joins_keep_every_row` |  |
| Points outside Brazil are kept | `int_zip_coordinates.sql` | `points_outside_brazil_do_not_move_a_zip_prefix` |  |
| Products without a category are dropped | `fct_category_orders.sql` | `seller_and_category_revenue_matches_orders`, `joins_keep_every_row` |  |
| Handing over exactly at the limit counts as late | `fct_seller_orders.sql` | `sellers_share_the_outcome_but_not_the_revenue` |  |
| Sellers who left are ranked | `seller_scorecard.sql` | `priority_rank_skips_small_and_inactive_sellers` |  |
| Closing a ticket exactly at the limit is a breach | `fct_support_tickets.sql` | `sla_breach_and_return_window` |  |
| Customers count as at risk after 90 days | `dim_customer.sql` | `at_risk_customers_are_away_and_unhappy` |  |
| Touches that nobody opened are dropped | `fct_campaign_touches.sql` | `crm_marts_keep_every_raw_row` |  |
| A mart column is renamed | `fct_orders.sql` | `contract on fct_orders` |  |
| A mart column changes type | `dim_seller.sql` | `contract on dim_seller` |  |
| Every item counts as heavy freight | `fct_category_orders.sql` | `freight_adds_up_per_category` |  |
| A fact table is built without its access rule | `fct_seller_orders.sql` | `every_mart_has_an_access_rule` |  |
| A touch is marked as converted without a purchase | raw data | `crm_conversions_are_real_purchases` |  |
| A contact who received campaigns has not accepted marketing | raw data | `crm_touches_need_consent_and_a_first_purchase` |  |
| A ticket opens before its order | raw data | `crm_tickets_follow_their_order` |  |
| An open deal has a close date | raw data | `crm_open_deals_need_an_active_seller` |  |
| An account starts after its first sale | raw data | `crm_accounts_match_seller_activity` | 4 |
| An account version starts one moment too late | `fct_order_items.sql` | `items_get_the_account_version_of_their_purchase` |  |
| The first account version starts at its first change instead of its first day | `dim_account.sql` | `crm_account_versions_have_no_gap_or_overlap`, `crm_items_have_one_account_version` |  |
| An account changes, but its date of change does not | raw data | `crm_current_accounts_match_the_latest_extract` |  |
| A monthly batch contains a date from a later month | raw data | `monthly_batches_know_nothing_later` |  |

A contract is the list of columns and types that each mart promises. It stops the build before any test runs.

## Mistakes in the monthly replay

These only show when the data arrives in several batches. Each one was loaded in two batches, and `make replay-check` stopped:

| Mistake | Where | What the replay answered |
|---|---|---|
| A review that arrives later does not update its order | `only_changed_orders.sql` | The replayed facts differ from a full rebuild. |
| An order whose status changes is not processed again | `only_changed_orders.sql` | The replayed facts differ from a full rebuild. |
| Staging keeps the first version of an order instead of the latest | `stg_orders.sql` | ... orders are not in their final state after the last batch. |

## Mistakes in who can read what

These leave the data right, so no dbt test notices them. `security/check.py` signs in as each role, and stopped:

| Mistake | Where | What the check answered |
|---|---|---|
| The access rule of the customers lets every row through | `dim_customer.sql` | ... does not see exactly its own rows of dim_customer |
| The seller scorecard, which adds up all regions, is opened to the regional teams | `seller_scorecard.sql` | ... can read marts.seller_scorecard |
| Head office is missing one region | `security_user_region` | ... head_office does not see all of fct_orders |

## Warnings

These tests report known oddities of the source. They warn and do not stop the build. The made-up dataset contains each oddity, so each one fires there too:

- `warn_carrier_date_out_of_order`
- `warn_counted_order_without_items`
- `warn_delivered_without_delivery_date`
- `warn_payments_differ_from_items`
