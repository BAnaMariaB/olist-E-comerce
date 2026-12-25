# Findings and recommendations

**Where are we losing customers and revenue, and what should we fix first?**

BRL 2.97 million of the BRL 15.74 million sold (18.9%) is **revenue at risk**: orders that arrived late or were scored 1 or 2. The order of work I recommend:

1. **Protect deliveries in peak months, starting with Rio de Janeiro.** Late orders score 2.27 on average, against 4.29 for orders on time.
2. **Coach the 20 sellers on the scorecard.** They bring in 9.9% of revenue but hold about half of what could be recovered from the 586 active sellers with enough orders to rank.
3. **Keep the retention budget small and test it.** Only 3.0% of customers buy again, and nothing we measured sets them clearly apart.

These figures show what goes together, not what causes what. Each number comes from a query in [dbt/analyses](../dbt/analyses), named after its question.

## Why did it change?

### 1. Why do review scores drop in some months?
**Finding:** late deliveries. In November 2017, February 2018 and March 2018 the average score was 3.83, against 4.16 in the other months. The share of late orders among those reviewed rose from 4.3% to 14.5%.

**Size:** that shift alone matches 63% of the drop. Changes in category mix match 1%, and changes in seller mix 8%. The rest is lower scores within each group: late orders were judged more harshly in those months, and orders on time slightly so. Base: 21,300 reviewed orders in the three months, 77,030 in the others.

**Action:** before a peak, promise longer delivery times. By March 2018 the average promise had been cut to 23 days, from 28 in December, while the carriers were taking longer.

### 2. Which states drive late deliveries, and on which leg?
**Finding:** Rio de Janeiro, on the carrier leg. It receives 13% of deliveries but 23% of the late ones: 1,495 of 6,534. That is 659 more than it would have at the national rate, and the next state, Bahia, has 175 more. São Paulo has the most late orders (1,820), but only because of its volume: its rate is 4.5%, below the national 6.8%.

**Size:** a late order spends 19.9 more days with the carrier than an order on time, and 3.0 more days with the seller. Sellers still matter: when they hand the parcel over after their deadline, 20.7% arrive late, against 5.3% otherwise. In Rio, 1,039 of the 1,495 late orders were bought in November and December 2017 and February and March 2018.

**Action:** review the carrier contract for Rio, with a capacity commitment for peak months. Alert sellers before their handover deadline.

## How are we performing?

### 3. Does revenue grow through more orders or bigger ones?
**Finding:** more orders. Revenue from January to August grew 140% between 2017 and 2018, from BRL 3.57 million to BRL 8.59 million. Orders grew 137% and the average order value 1.3%.

**Size:** order volume explains 98.5% of the growth. But volume has stopped growing: 6,266 orders a month from June to August 2018, against 6,993 from January to March.

**Action:** treat 2018 as a plateau when setting targets. Average order value has barely moved in 20 months, so test bundles: it is the lever that has not been used.

### 4. Which categories combine high revenue with poor reviews?
**Finding:** two, for different reasons.
- **Bed, bath and table** is the third largest category (BRL 1.24 million) and has the most revenue at risk: BRL 263,004. Its score is 3.97 over 9,313 reviews, spread over 196 sellers.
- **Office furniture** has the lowest score of the 22 categories with 1,000 orders or more: 3.62 over 1,263 reviews. It is smaller (BRL 342,073), but 29% of that is at risk. One seller, `7c67e144`, makes 64% of its revenue. Without that seller's orders, the score is 3.86.

**Action:** for office furniture, start with that one seller, who is also first on the list in question 7. For bed, bath and table, read the comments of low reviews for product or description problems: even orders on time score only 4.14.

## Who are the customers?

### 5. How many buy again, and what sets them apart?
**Finding:** 3.0% (2,887 of 94,986), and little sets them apart. Almost a third of them (896) placed the second order within 24 hours, which looks more like one shopping session than loyalty.

**Size:** of 56,332 first-time buyers followed for 180 days, 2.0% came back on another day.

| First order | Came back | Base |
|---|---|---|
| Two items or more | 2.8% | 5,551 |
| One item | 1.9% | 50,781 |
| Included bed, bath and table | 2.8% | 5,497 |
| On time | 2.0% | 51,560 |
| Late | 1.6% | 3,667 |

The gap between late and on time rests on 59 returning customers, so it may be chance.

**Action:** do not expect better delivery alone to fix repeat purchases. Fix it for the reviews, and test a follow-up offer after a bed, bath and table order, where more people come back.

### 6. Which segments justify a retention budget?
**Finding:** customers who have already bought twice and did so recently. I built the segments as they stood on 28 February 2018 and counted what each bought in the next 180 days.

| Segment | Customers | Came back | Revenue per customer, BRL |
|---|---|---|---|
| Repeat, recent | 761 | 5.7% | 12.06 |
| Repeat, lapsed | 921 | 2.9% | 3.96 |
| One-time, recent, high value | 8,585 | 1.3% | 2.38 |
| Other one-time customers | 46,358 | 1.1% | 1.59 |

**Size:** the best segment is tiny: 43 customers came back and spent BRL 9,178 in total.

**Action:** limit the budget to repeat, recent customers and to one-time, recent, high-value ones. Spend well below the last column, which is sales and not profit. Leave out a random group to measure whether the campaign changes anything.

## What should we do first?

### 7. If only 20 sellers could be fixed, which ones?
**Finding:** the 20 on the [seller scorecard](screenshots/seller_scorecard.png). Bringing each one to the marketplace's average share of revenue at risk would recover BRL 162,640.

**Size:** that is 49% of what all 586 ranked sellers could recover. Choosing the 20 sellers with the most revenue at risk instead would recover BRL 109,127, because that list mostly picks the largest sellers, including good ones.

**Action:** start with `7c67e144` (BRL 31,380 recoverable), `5dceca12` (17,700) and `2eb70248` (14,325). Seven of the 20 hand over more than a quarter of their parcels late: give those a handover target. For the others, look at the product first.

### 8. Where is freight high enough to hurt orders?
**Finding:** freight is heaviest on electronics and telephony, and in the north and northeast. The data does not show that it hurts the orders that were placed, and it cannot show the customers who left because of it.

**Size:** freight is at least half the price for 61% of electronics items and 44% of telephony items, against 17% overall. The average ratio is 0.55 in Maranhão and 0.27 in São Paulo. Yet at similar prices, on-time orders with high freight score only 0.05 to 0.07 lower. The main cause is the price: 71% of items under BRL 30 carry freight of half their price or more.

**Action:** test a minimum basket or a bundle for items under BRL 30, starting with electronics and telephony. Record abandoned baskets, which is the only way to answer this question fully.

## Method demonstration: the CRM layer (synthetic data)

**These two answers say nothing about Olist.** The campaigns and tickets are invented, as described in [how the CRM data is made](crm_generation_assumptions.md). They show how I would answer the questions with real CRM data.

### 9. Which campaign channel converts best per BRL of budget? (synthetic data)
**Finding:** email, with 61 conversions per BRL 1,000, against 22 for SMS and 8 for paid social. The reason is its cost, which is an assumption. Its conversion rate is not better.

| Channel | Touches | Conversions | Conversion rate, with 95% margin | Budget, BRL | Per BRL 1,000 |
|---|---|---|---|---|---|
| Email | 72,366 | 235 | 0.32% (0.28 to 0.37) | 3,847 | 61.1 |
| SMS | 43,086 | 146 | 0.34% (0.28 to 0.39) | 6,709 | 21.8 |
| Paid social | 28,733 | 115 | 0.40% (0.33 to 0.47) | 15,330 | 7.5 |

**Size:** the three margins overlap, so the gaps in conversion rate can be chance. The gap in cost per conversion cannot: BRL 16 by email, 133 by paid social.

**Action, if the data were real:** move budget to email, and keep a group that receives nothing. Without it, nobody can tell how many of these customers would have bought anyway.

### 10. Do late support answers go with fewer repeat purchases? (synthetic data)
**Finding:** no visible link. Within 180 days, 2.4% of customers whose ticket was closed late bought again (23 of 943), against 2.7% when it was closed in time (83 of 3,116).

**Size:** the gap is 0.2 points, with a margin of 1.1 points either way. With so few returning customers, only a gap of more than about a point would show.

**Action, if the data were real:** do not justify faster support by repeat purchases. Measure satisfaction after each ticket instead, which every customer can answer.

## Limits
- **Revenue at risk is not lost revenue.** These orders were paid. It measures sales that came with a bad experience.
- **An order with several sellers counts against each of them**, because the data does not say who caused the problem.
- **The data ends in 2018** and has no costs, so nothing here is about profit.
