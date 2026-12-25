# 0011: Revenue at risk, and ranking sellers by what can be recovered

**Status:** accepted, 2026-12-25

## Context
Question 7 asks which 20 sellers would recover the most "revenue at risk". The brief does not define the term.

## Decision
- **At risk:** an order that counts as revenue and arrived late or was scored 1 or 2.
- **Recoverable:** the seller's revenue at risk above the marketplace share (18.9%). No seller can bring it to zero, but doing as well as the whole marketplace is realistic.
- **Ranked:** sellers with at least 30 orders and a sale in the last 180 days of the data. A seller who left cannot be coached.

The rules are in `fct_orders` and `seller_scorecard`, with a unit test each.

## Rejected
- **Ranking by total revenue at risk:** it mostly lists the largest sellers, including good ones. Those 20 would recover BRL 109,127, against BRL 162,640.
- **Late deliveries only:** 61% of revenue at risk comes from orders with a low score that were not late.
- **Counting only orders where the seller was at fault:** the data does not say who was at fault.

## Consequences
- A seller in an order with several sellers can be marked down for someone else's mistake.
- The ranking covers the whole period and does not follow a date filter.
