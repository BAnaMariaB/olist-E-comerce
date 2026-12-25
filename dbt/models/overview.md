{% docs __overview__ %}
# Olist BI & CRM

Real Brazilian marketplace orders, modelled as two fact tables and six dimensions.
A synthetic CRM layer is built on top of them.

| KPI | How to compute it |
|---|---|
| Revenue (GMV) | `sum(revenue)` on `fct_order_items` or `fct_orders` |
| Orders | `sum(is_revenue_status)` on `fct_orders` |
| Average order value | Revenue / Orders |
| Late-delivery rate | `sum(is_late) / sum(is_delivered_with_dates)` on `fct_orders` |
| Delivery time | `avg(delivery_days)` on `fct_orders` |
| Average review score | `avg(review_score)` on `fct_orders` |
| Repeat-purchase rate | `sum(is_repeat) / sum(has_purchased)` on `dim_customer` |
| Freight ratio | `avg(freight_ratio)` on `fct_order_items`, or `sum(freight_ratio_total) / sum(priced_item_count)` on `fct_category_orders` |
| Cancellation rate | `sum(is_canceled) / count(*)` on `fct_orders` |

KPIs on **synthetic data** (models tagged `synthetic`):

| KPI | How to compute it |
|---|---|
| Open, click and conversion rate | `sum(opens)`, `sum(clicks)` or `sum(conversions)` / `sum(touches)` on `campaign_scorecard` |
| Conversions per BRL 1,000 | `sum(conversions) / sum(budget_thousand_brl)` on `campaign_scorecard` |
| SLA breach rate | `sum(is_sla_breached) / sum(is_closed)` on `fct_support_tickets` |
| Return rate after a ticket | `sum(has_bought_again) / sum(is_followed_180_days)` on `fct_support_tickets` |
| Win rate | `sum(is_won) / sum(is_decided)` on `fct_opportunities` |
| Average deal size | `sum(won_amount_brl) / sum(is_won)` on `fct_opportunities` |
| At-risk customers | `sum(is_at_risk_customer)` on `dim_customer` |

Dashboards only sum, count, average and divide these columns. Every rule on status or dates is in the models.
{% enddocs %}
