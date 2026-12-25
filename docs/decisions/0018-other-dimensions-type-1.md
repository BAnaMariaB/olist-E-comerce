# 0018: The other dimensions keep only the current state

**Status:** accepted, 2026-12-25

## Context
`dim_account` keeps its history. The same could be done for customers, sellers, products and zip codes.

## Decision
They stay Type 1: one row each, overwritten at every build.

- **Sellers, products, geography:** the source gives one state without dates. There is no history to keep.
- **Customers:** a person can order to several addresses, but each order already carries its own delivery place in `fct_orders`. The segment in `dim_customer` describes the customer today, which is what a retention budget needs.

## Rejected
- **Type 2 everywhere:** more joins on date ranges, each of which can duplicate rows, for versions that would never differ.
- **History of the customer segment:** useful to follow how customers move between segments, but none of the ten business questions asks for it.

## Consequences
- "Which segment was this customer in when they bought?" cannot be answered from `dim_customer`. [q6_segment_backtest.sql](../../dbt/analyses/q6_segment_backtest.sql) recalculates segments at an earlier date instead.
