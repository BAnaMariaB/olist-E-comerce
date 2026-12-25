# KPI reconciliation

Two questions a manager may ask: do the BI tools show the same numbers, and which revenue figure is right?

## 1. Do the BI tools agree?

**Yes: 8 KPIs, compared three ways and under three filters, give 24 equal rows.**

- **Reference SQL** reads the staging views and repeats the KPI rules on purpose. A mistake in the marts or in a dashboard would show up as a difference.
- **Metabase** values come from the dashboard tiles, with the filter applied as a user would. `make check-dashboards` reads them and rewrites this table.
- **Power BI** values come from [powerbi_check.md](powerbi_check.md), run by hand in Power BI Desktop on 2026-12-25.

<!-- table -->
| KPI | Filter | Reference SQL | Metabase | Power BI | Difference |
|---|---|---|---|---|---|
| Revenue (GMV) | No filter | 15,735,527.03 | 15,735,527.03 | 15,735,527.03 | none |
| Orders | No filter | 98,202 | 98,202 | 98,202 | none |
| Average order value | No filter | 160.236319 | 160.236319 | 160.236319 | none |
| Revenue at risk | No filter | 2,970,556.37 | 2,970,556.37 | 2,970,556.37 | none |
| Average review score | No filter | 4.086265 | 4.086265 | 4.086265 | none |
| Late-delivery rate | No filter | 0.067731 | 0.067731 | 0.067731 | none |
| Cancellation rate | No filter | 0.012409 | 0.012409 | 0.012409 | none |
| Repeat-purchase rate | No filter | 0.030394 | 0.030394 | 0.030394 | none |
| Revenue (GMV) | State RJ | 2,115,667.56 | 2,115,667.56 | 2,115,667.56 | none |
| Orders | State RJ | 12,697 | 12,697 | 12,697 | none |
| Average order value | State RJ | 166.627358 | 166.627358 | 166.627358 | none |
| Revenue at risk | State RJ | 539,865.67 | 539,865.67 | 539,865.67 | none |
| Average review score | State RJ | 3.877118 | 3.877118 | 3.877118 | none |
| Late-delivery rate | State RJ | 0.121053 | 0.121053 | 0.121053 | none |
| Cancellation rate | State RJ | 0.011983 | 0.011983 | 0.011983 | none |
| Repeat-purchase rate | State RJ | 0.033829 | 0.033829 | 0.033829 | none |
| Revenue (GMV) | Year 2018 | 8,593,303.96 | 8,593,303.96 | 8,593,303.96 | none |
| Orders | Year 2018 | 53,531 | 53,531 | 53,531 | none |
| Average order value | Year 2018 | 160.529487 | 160.529487 | 160.529487 | none |
| Revenue at risk | Year 2018 | 1,701,634.00 | 1,701,634.00 | 1,701,634.00 | none |
| Average review score | Year 2018 | 4.089084 | 4.089084 | 4.089084 | none |
| Late-delivery rate | Year 2018 | 0.077269 | 0.077269 | 0.077269 | none |
| Cancellation rate | Year 2018 | 0.008869 | 0.008869 | 0.008869 | none |
| Repeat-purchase rate | Year 2018 | 0.030394 | 0.030394 | 0.030394 | none |
<!-- end of table -->

The table shows the decimals recorded from Power BI. The repeat-purchase rate for 2018 equals the one without a filter on purpose: it describes a customer's whole history.

The tools agree because neither holds a rule. [metric_inventory.md](metric_inventory.md) lists all 53 Metabase questions and 10 Power BI measures, and an automatic test fails if one of them does more than sum, count, average or divide.

## 2. Items or payments: which revenue is right?

Olist's data gives two revenue figures:

| Measured from | Revenue, BRL |
|---|---|
| Items: price plus freight, for orders whose status counts as revenue | 15,735,527.03 |
| Payments: everything customers paid | 16,008,872.12 |
| **Gap** | **273,345.09 (1.7%)** |

**99% of the gap is about which orders count, not about amounts.** Customers paid for orders that were later canceled, unavailable or never went past `created`. The items figure leaves those out.

| Cause | Orders | Gap, BRL |
|---|---|---|
| Canceled orders | 625 | 143,255.60 |
| Unavailable orders | 609 | 126,479.51 |
| Orders still at `created` | 5 | 688.10 |
| Paid more than the items, in installments | 233 | 3,031.39 |
| Paid more than the items, in one go | 6 | 6.25 |
| Paid less than the items | 19 | -198.63 |
| Rounding, up to 5 cents per order | 316 | -0.63 |
| No items in the source | 3 | 226.96 |
| No payment in the source | 1 | -143.46 |
| No difference | 97,624 | 0.00 |
| **Total** | **99,441** | **273,345.09** |

On the 98,202 orders that count as revenue, the two figures differ by only BRL 2,921.88, or 0.02%.

**Installments** look like interest: 233 of the 239 orders paid above their price were paid in installments, typically about 11% more. The data has no interest column, so this is a likely explanation, not a proven one.

### Which figure to use

| Who | Figure | Why |
|---|---|---|
| Head of Marketplace Operations, category managers, seller success team, CRM lead | **Items** | It can be split by product and seller, and leaves out canceled sales |
| Logistics lead | **Items** | Freight is a separate amount for each item |
| Finance, to match money received | **Payments** | It is what customers paid, including orders that may have to be refunded |

Items stay the only figure called "revenue" on the dashboards ([decision 0003](decisions/0003-revenue-definition.md)). Payments are called "payment total".

**What the data cannot tell:** whether canceled orders were refunded. BRL 269,735.11 was paid on canceled and unavailable orders, and the source has no refund column. That is a question for finance.

The query is [kpi_dispute_items_vs_payments.sql](../dbt/analyses/kpi_dispute_items_vs_payments.sql). At every build, `warn_payments_differ_from_items` lists the orders where the amounts differ by more than 5 cents.
