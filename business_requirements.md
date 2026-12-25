# Business requirements

**Status:** version 1, base tier. The scenario is fictional; the Olist transactions are real and anonymised.

## The question

Review scores are slipping and few customers come back. Olist's Head of Marketplace Operations asks: **"Where are we losing customers and revenue, and what should we fix first?"**

## Who needs what

| Stakeholder | Decision to support | Dashboard page |
|---|---|---|
| Head of Marketplace Operations | What to fix first | Executive overview |
| Logistics lead | Which states and which delivery leg to work on | Delivery performance |
| Category managers | Which categories to grow or repair | Category performance |
| Seller success team | Which sellers to coach or drop | Seller scorecard |
| CRM / marketing lead | Who to retain, through which channel | Customers & CRM (synthetic data) |

## KPIs

| KPI | Definition |
|---|---|
| Revenue (GMV) | Sum of `price + freight_value` for items of orders that are `delivered`, `shipped`, `invoiced`, `processing` or `approved` |
| Orders | Distinct `order_id`, same status filter |
| Average order value | Revenue / Orders |
| Late-delivery rate | Delivered orders that arrived after the estimated date / delivered orders with both dates |
| Delivery time | Days from purchase to delivery to the customer, delivered orders only |
| Average review score | Mean of one score per order, using the latest review |
| Repeat-purchase rate | Customers with 2 or more orders / customers with at least 1, by `customer_unique_id` |
| Freight ratio | `freight_value / price`, per item |
| Cancellation rate | `canceled` or `unavailable` orders / all orders |

## Scope

- **In:** orders, items, payments, reviews, customers, sellers, products, geography, and a synthetic CRM layer.
- **Out:** profit and margin (no cost data), web traffic and conversion funnel (no session data), forecasting, real-time refresh.

## Done when

- One command builds the warehouse from the raw CSVs, and all dbt tests pass.
- Revenue in the marts equals revenue in raw `order_items` to the cent.
- Each business question has a finding, its size with the base it rests on, and a recommended action.
- Every chart that uses CRM data is labelled "synthetic data".

---

## Requirements log

Questions I would have asked the stakeholder, what I assumed instead, and what changes if I am wrong.

| # | Question | Assumption | If wrong |
|---|---|---|---|
| 1 | Does revenue include freight? | Yes, it is what the customer pays | Revenue and average order value fall; category ranking may change |
| 2 | Do orders not yet delivered count as revenue? | Yes, from `approved` onwards | Recent months fall the most |
| 3 | Is an order late against the estimate shown to the customer, or a fixed number of days? | Against the estimate | The late rate and the ranking of states both change |
| 4 | If an order has several reviews, which one counts? | The latest | Scores move only for those orders |
| 5 | Does a repeat purchase need to be delivered? | No. The status filter used for revenue applies | The repeat rate falls slightly |
| 6 | When an order has several sellers, who owns a late delivery or a bad review? | Every seller in the order | Some sellers look worse than they are; the scorecard says so |
| 7 | From how many orders is a seller or category rate reliable? | 30 orders, for sellers | More or fewer sellers appear in rankings |
| 8 | Which months can be compared? | January 2017 to August 2018. The months outside have at most 324 orders, and November 2016 has none | Trend charts start or end elsewhere |
