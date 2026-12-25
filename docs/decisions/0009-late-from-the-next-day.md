# 0009: An order is late from the day after the promised date

**Status:** accepted, 2026-12-25

## Context
The first KPI definition compared two timestamps: delivery later than estimate. Olist stores the estimate as midnight at the start of the promised day, so an order that arrived that afternoon counted as late. This concerns 1,292 orders.

## Decision
Compare calendar days. An order is late when its delivery day is after its estimated day.

## Rejected
- **Comparing timestamps:** gives a late rate of 8.11% instead of 6.77%, by counting orders that arrived on the day the customer was promised. Those orders average a review score of 4.03, close to orders that arrived earlier (4.29) and far from orders that arrived later (2.27).

## Consequences
- The late-delivery rate is 6.77%: 6,534 of 96,470 delivered orders.
- Published analyses of this dataset that compare timestamps will show a higher rate.
