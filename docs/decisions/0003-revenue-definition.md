# 0003: Revenue is item price plus freight, filtered by order status

**Status:** accepted, 2026-12-25

## Context
Olist gives two ways to measure revenue: from items (`price + freight_value`) or from payments (`payment_value`). They may not agree, and only one can be the official figure.

## Decision
Revenue is the sum of `price + freight_value` over items of orders with status `delivered`, `shipped`, `invoiced`, `processing` or `approved`. Orders that are `canceled`, `unavailable` or `created` are excluded. The filter is written once, in dbt, and never in a dashboard.

## Rejected
- **Payments:** a payment belongs to the whole order, so it cannot be split by product or seller without an allocation rule. Questions 4 (categories) and 7 (sellers) need that split.
- **Delivered orders only:** cleaner, but it understates the latest months, when orders are still on their way.
- **Price without freight:** hides part of what the customer pays, and freight is the subject of question 8.

## Consequences
- This is sales volume through the marketplace (GMV), not Olist's own income. Dashboards must label it that way.
- Payments give BRL 273,345.09 more. [kpi_reconciliation.md](../kpi_reconciliation.md) explains the gap and says who should use which figure.
