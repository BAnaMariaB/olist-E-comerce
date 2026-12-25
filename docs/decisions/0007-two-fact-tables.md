# 0007: Two fact tables, with the revenue flag on both

**Status:** accepted, 2026-12-25

## Context
Products and sellers belong to an item. Delivery, reviews and payments belong to the whole order. Dashboards need both, and the brief asks that no status rule be written in a BI tool.

## Decision
- `fct_order_items` has one row per item, for revenue by product or seller.
- `fct_orders` has one row per order, for delivery, reviews, payments and cancellations.
- `order_status`, `is_revenue_status` and `revenue` are on both. They come from one model, `int_orders`, where the rule is written once.
- 0/1 flags are never empty. An order that cannot be measured has 0 in both the numerator and the denominator.

## Rejected
- **One fact at item level:** an order with five items would count its review five times.
- **Status only on the order fact:** nothing is repeated, but every revenue chart by category would need a join between two facts, which is easy to get wrong in a BI tool.

## Consequences
- Revenue can be read from either table. A test checks that both equal raw to the cent.
- When the monthly replay changes an order's status, both facts must be updated together.
- Review scores by category or seller need an order counted once per category or seller. That table comes with the dashboards that use it.
