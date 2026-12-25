# What the data check found

Read from [download_check.md](download_check.md), on Kaggle version 2 of the dataset (last updated 2021-10-01). All nine files have the columns the brief expects, and every row loaded.

## Where the data differs from the brief, or adds to it

| Finding | Size | What the data model will do |
|---|---|---|
| `review_id` is not unique: the same review can be attached to several orders | 814 extra rows out of 99,224 | Use `review_id` + `order_id` as the key |
| "Latest review by creation date" can be a tie | 156 orders | Break ties with the later `review_answer_timestamp`, which is never tied |
| Some orders that count as revenue have no items, so no revenue | 3 of 98,202 orders | Keep them in the order count, as the KPI is defined. The effect on average order value is negligible |
| Two product categories have no English translation | 13 products: `pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos` | Add both translations in a dbt seed |
| Some products have no category | 610 of 32,951 products | Label them `unknown` |
| Some zip codes are not in the geolocation file | 278 of 99,441 customer rows, 7 of 3,095 sellers | Keep them, with empty coordinates. City and state come from the customer or seller row |
| Some delivered orders have no delivery date | 8 of 96,478 | Leave them out of delivery time and the late rate |
| Some canceled orders do have a delivery date | 6 of 625 | Leave them out: both KPIs count delivered orders only |
| Some delivered orders reached the carrier before the purchase, or after the delivery | 188 of 96,478 | Keep their delivery time, but leave the seller and carrier legs empty |
| The estimated delivery date is always at midnight, so comparing times would count a delivery during the promised day as late | 1,292 orders | Compare days, so these orders are on time. See [decision 0009](decisions/0009-late-from-the-next-day.md) |
| Some geolocation points lie outside Brazil | 42 of 1,000,163 | Leave them out of the average position |

## Choices that follow

- **Trend charts run from January 2017 to August 2018.** Before that, no month has more than 324 orders and November 2016 has none. After that, there are 20 orders in two months.
- **The revenue figure to reconcile against is BRL 15,735,527.03**, from 112,101 items in 98,199 orders.
- **Repeat purchases are rare:** 2,997 of 96,096 customers (3.1%) ordered more than once, counting every status. With the KPI's status filter it is 2,887 of 94,986 (3.0%). Retention analysis will rest on small groups.
