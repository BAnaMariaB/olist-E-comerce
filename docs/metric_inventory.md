# Every question and measure

Written by `uv run python -m metabase.inventory`. An automatic test fails when this list is out of date, or when a question or measure contains a business rule.

**What is allowed:** sum, count, average and divide columns of the marts, group by them, and keep rows where a ready-made 0/1 column equals 1. A status list, a date comparison or a threshold is not allowed: those are in the dbt models.

## Metabase

### 1. Executive overview

| Question | Table | Calculation | Grouped by | Only rows where |
|---|---|---|---|---|
| Revenue (GMV) | `fct_orders` | Revenue (GMV): `sum(revenue)` |  |  |
| Orders | `fct_orders` | Orders: `sum(is_revenue_status)` |  |  |
| Average order value | `fct_orders` | Average order value: `sum(revenue) / sum(is_revenue_status)` |  |  |
| Revenue at risk | `fct_seller_orders` | Revenue at risk: `sum(revenue_at_risk)` |  |  |
| Average review score | `fct_orders` | Average review score: `avg(review_score)` |  |  |
| Late-delivery rate | `fct_orders` | Late-delivery rate: `sum(is_late) / sum(is_delivered_with_dates)` |  |  |
| Cancellation rate | `fct_orders` | Cancellation rate: `sum(is_canceled) / count(*)` |  |  |
| Repeat-purchase rate | `dim_customer` | Repeat-purchase rate: `sum(is_repeat) / sum(has_purchased)` |  |  |
| Revenue per month | `fct_orders` | Revenue (GMV): `sum(revenue)` | `purchase_date:month` | `purchase_date>dim_date.is_trend_period` = 1 |
| Orders per month | `fct_orders` | Orders: `sum(is_revenue_status)` | `purchase_date:month` | `purchase_date>dim_date.is_trend_period` = 1 |
| Average order value per month | `fct_orders` | Average order value: `sum(revenue) / sum(is_revenue_status)` | `purchase_date:month` | `purchase_date>dim_date.is_trend_period` = 1 |
| Average review score per month | `fct_orders` | Average review score: `avg(review_score)` | `purchase_date:month` | `purchase_date>dim_date.is_trend_period` = 1 |
| Late-delivery rate per month | `fct_orders` | Late-delivery rate: `sum(is_late) / sum(is_delivered_with_dates)` | `purchase_date:month` | `purchase_date>dim_date.is_trend_period` = 1 |
| Customers by segment | `dim_customer` | Customers: `count(*)` | `rfm_segment` |  |
| Revenue by segment | `dim_customer` | Revenue (GMV): `sum(revenue)` | `rfm_segment` |  |

### 2. Delivery performance

| Question | Table | Calculation | Grouped by | Only rows where |
|---|---|---|---|---|
| Late-delivery rate (delivery page) | `fct_orders` | Late-delivery rate: `sum(is_late) / sum(is_delivered_with_dates)` |  |  |
| Late orders | `fct_orders` | Late orders: `sum(is_late)` |  |  |
| Delivery time (days) | `fct_orders` | Delivery time (days): `avg(delivery_days)` |  |  |
| Seller leg (days) | `fct_orders` | Seller leg (days): `avg(seller_leg_days)` |  |  |
| Carrier leg (days) | `fct_orders` | Carrier leg (days): `avg(carrier_leg_days)` |  |  |
| Average days per leg, by delivery outcome | `fct_orders` | Seller leg (days): `avg(seller_leg_days)`<br>Carrier leg (days): `avg(carrier_leg_days)` | `delivery_outcome` | `is_delivered_with_dates` = 1 |
| Late-delivery rate by seller handover | `fct_seller_orders` | Late-delivery rate: `sum(is_late) / sum(is_delivered_with_dates)` | `handover_outcome` | `has_handover_dates` = 1 |
| Late orders by state | `fct_orders` | Late orders: `sum(is_late)` | `delivery_state` |  |
| Delivery by state | `fct_orders` | Delivered orders: `sum(is_delivered_with_dates)`<br>Late orders: `sum(is_late)`<br>Late-delivery rate: `sum(is_late) / sum(is_delivered_with_dates)`<br>Seller leg (days): `avg(seller_leg_days)`<br>Carrier leg (days): `avg(carrier_leg_days)` | `delivery_state` |  |
| Average review score by delivery outcome | `fct_orders` | Average review score: `avg(review_score)` | `delivery_outcome` |  |
| Late-delivery rate per month (delivery page) | `fct_orders` | Late-delivery rate: `sum(is_late) / sum(is_delivered_with_dates)` | `purchase_date:month` | `purchase_date>dim_date.is_trend_period` = 1 |

### 3. Category performance

| Question | Table | Calculation | Grouped by | Only rows where |
|---|---|---|---|---|
| Revenue (category page) | `fct_category_orders` | Revenue (GMV): `sum(revenue)` |  |  |
| Share of revenue at risk | `fct_category_orders` | Share of revenue at risk: `sum(revenue_at_risk) / sum(revenue)` |  |  |
| Freight ratio | `fct_category_orders` | Freight ratio: `sum(freight_ratio_total) / sum(priced_item_count)` |  |  |
| Revenue at risk by category | `fct_category_orders` | Revenue at risk: `sum(revenue_at_risk)` | `category` |  |
| The 20 largest categories | `fct_category_orders` | Revenue (GMV): `sum(revenue)`<br>Orders: `sum(is_revenue_status)`<br>Average review score: `avg(review_score)`<br>Late-delivery rate: `sum(is_late) / sum(is_delivered_with_dates)`<br>Share of revenue at risk: `sum(revenue_at_risk) / sum(revenue)` | `category` |  |
| Freight ratio by state | `fct_category_orders` | Freight ratio: `sum(freight_ratio_total) / sum(priced_item_count)` | `delivery_state` |  |
| Freight in the 20 categories with the most items | `fct_category_orders` | Items: `sum(item_count)`<br>Freight ratio: `sum(freight_ratio_total) / sum(priced_item_count)`<br>Items with freight at half the price or more: `sum(high_freight_items) / sum(item_count)` | `category` |  |

### 4. Seller scorecard

| Question | Table | Calculation | Grouped by | Only rows where |
|---|---|---|---|---|
| Sellers in the ranking | `seller_scorecard` | Sellers: `sum(is_ranked)` |  |  |
| Revenue at risk (all sellers) | `seller_scorecard` | Revenue at risk: `sum(revenue_at_risk)` |  |  |
| Recoverable from the top 20 | `seller_scorecard` | Recoverable revenue: `sum(top_20_recoverable_revenue)` |  |  |
| Late-handover rate | `fct_seller_orders` | Late-handover rate: `sum(is_handover_late) / sum(has_handover_dates)` |  |  |
| The 20 sellers to fix first | `seller_scorecard` | columns as they are |  | `is_top_20` = 1 |
| Late handovers and review score, sellers in the ranking | `seller_scorecard` | columns as they are |  | `is_ranked` = 1 |

### 5. Customers & CRM (synthetic data)

| Question | Table | Calculation | Grouped by | Only rows where |
|---|---|---|---|---|
| At-risk customers (synthetic data) | `dim_customer` | At-risk customers: `sum(is_at_risk_customer)` |  |  |
| Campaign conversion rate (synthetic data) | `campaign_scorecard` | Conversion rate: `sum(conversions) / sum(touches)` |  |  |
| SLA breach rate (synthetic data) | `fct_support_tickets` | SLA breach rate: `sum(is_sla_breached) / sum(is_closed)` |  |  |
| Win rate (synthetic data) | `fct_opportunities` | Win rate: `sum(is_won) / sum(is_decided)` |  |  |
| Conversions per R$ 1,000 (synthetic data) | `campaign_scorecard` | Conversions per R$ 1,000: `sum(conversions) / sum(budget_thousand_brl)` | `channel` |  |
| Channel results (synthetic data) | `campaign_scorecard` | Touches: `sum(touches)`<br>Open rate: `sum(opens) / sum(touches)`<br>Click rate: `sum(clicks) / sum(touches)`<br>Conversions: `sum(conversions)`<br>Conversion rate: `sum(conversions) / sum(touches)`<br>Budget: `sum(budget_brl)` | `channel` |  |
| Campaign results (synthetic data) | `campaign_scorecard` | columns as they are |  |  |
| At-risk customers by segment (synthetic data) | `dim_customer` | At-risk customers: `sum(is_at_risk_customer)` | `rfm_segment` | `is_at_risk_customer` = 1 |
| Customers by lifecycle stage (synthetic data) | `dim_customer` | Customers: `count(*)` | `lifecycle_stage` |  |
| Support by category (synthetic data) | `fct_support_tickets` | Tickets: `count(*)`<br>Closed tickets: `sum(is_closed)`<br>SLA breach rate: `sum(is_sla_breached) / sum(is_closed)`<br>Open past deadline: `sum(is_open_past_deadline)` | `category` |  |
| Return rate by SLA outcome (synthetic data) | `fct_support_tickets` | Tickets followed: `sum(is_followed_180_days)`<br>Bought again: `sum(has_bought_again)`<br>Return rate: `sum(has_bought_again) / sum(is_followed_180_days)` | `sla_outcome` | `is_followed_180_days` = 1 |
| Support by state (synthetic data) | `fct_support_tickets` | Tickets: `count(*)`<br>Closed tickets: `sum(is_closed)`<br>SLA breach rate: `sum(is_sla_breached) / sum(is_closed)`<br>Open past deadline: `sum(is_open_past_deadline)` | `delivery_state` |  |
| Deals by stage (synthetic data) | `fct_opportunities` | Deals: `count(*)` | `stage` |  |
| Deals by account tier (synthetic data) | `fct_opportunities` | Deals: `count(*)`<br>Reached proposal: `sum(has_proposal) / count(*)`<br>Won or lost: `sum(is_decided)`<br>Win rate: `sum(is_won) / sum(is_decided)`<br>Average deal size: `sum(won_amount_brl) / sum(is_won)`<br>Open pipeline: `sum(open_amount_brl)` | `tier` |  |

`link>table.column` is a column of a linked table, and `:month` groups dates by month.

## Power BI

| Measure | DAX |
|---|---|
| Revenue (GMV) | `SUM(fct_orders[revenue])` |
| Orders | `SUM(fct_orders[is_revenue_status])` |
| Average order value | `DIVIDE(SUM(fct_orders[revenue]), SUM(fct_orders[is_revenue_status]))` |
| Average review score | `AVERAGE(fct_orders[review_score])` |
| Late-delivery rate | `DIVIDE(SUM(fct_orders[is_late]), SUM(fct_orders[is_delivered_with_dates]))` |
| Cancellation rate | `DIVIDE(SUM(fct_orders[is_canceled]), COUNTROWS(fct_orders))` |
| Revenue at risk | `SUM(fct_seller_orders[revenue_at_risk])` |
| Repeat-purchase rate | `DIVIDE(SUM(dim_customer[is_repeat]), SUM(dim_customer[has_purchased]))` |
| Customers | `COUNTROWS(dim_customer)` |
| Customer revenue | `SUM(dim_customer[revenue])` |
