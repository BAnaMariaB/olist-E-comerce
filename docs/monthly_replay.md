# Monthly replay

Olist is a single export: loaded once, nothing in it ever changes. The replay delivers the same data in 26 monthly batches, from September 2016 to October 2018, so that orders move from approved to shipped to delivered as they would in a live warehouse.

It exists to prove that the numbers stay right when data changes, not to save time. A full rebuild takes less than a minute at this volume, and the replay takes several.

```
make replay
```

This empties the database `olist_replay`, loads the 26 batches in order, and builds and tests the models after each one. The database behind the dashboards is not touched. The result is in [replay_check.md](replay_check.md).

## What happens for each month

1. **Load** the month's files into `raw`. Rows are only added; loading the same batch again replaces its own rows.
2. **Record the seller accounts** in a dbt snapshot, which keeps every version ([decision 0017](decisions/0017-snapshot-for-account-history.md)).
3. **Update the two fact tables.** Only the orders with a new or changed order, payment or review row are calculated again ([decision 0016](decisions/0016-incremental-facts-by-order.md)).
4. **Test** everything that exists so far.

## When does each row arrive?

Olist does not say, so these are assumptions.

| Data | Arrives in | Why |
|---|---|---|
| Orders, items, payments, customers | The month of the purchase | |
| An order again | Every month in which it was approved, handed to the carrier or delivered | Dates later than the end of the month are blank, and the status goes back to `shipped`, `approved` or `created` |
| Reviews | The month the review was created, or the month of its order if that is later | 33 of 99,224 reviews are dated in a month before their order |
| Products, sellers, categories, geolocation | The first batch | Reference data without dates |
| Synthetic seller accounts | Every month, all of them | The method needs a full extract to follow changes |
| The other synthetic CRM files | The last batch | They describe the end of the period |

Four limits follow from this:

- **Cancellations are known too early.** Olist gives no cancellation date, so `canceled` and `unavailable` apply from the order's first batch. In a real warehouse, past revenue would fall when an order is canceled later. This replay cannot show that.
- **`invoiced` and `processing` have no date either.** They apply as soon as the order is approved.
- **7,230 reviews (7%) were answered in a later month** than the one they arrive in, so their score is known slightly early.
- **The customer table and the campaign, ticket and deal tables are built only with the last batch**, because they need the CRM files that arrive with it.

## What it proves

| Check | How |
|---|---|
| Loading a batch twice changes nothing | One batch from the middle and the last one are loaded and built again. Every table keeps the same rows |
| Nothing is known too early | A dbt test looks for orders with a date later than the end of their batch |
| No change is lost | After the last batch, every order equals its row in the original export |
| Monthly updates give the same result as a full rebuild | Both facts are rebuilt from scratch in another schema. `EXCEPT ALL` finds no difference, in either direction |

GitHub repeats this on every pull request, with made-up data in two batches. `make prove` also checks that three mistakes, such as forgetting late reviews, make the comparison fail: [test_proof.md](test_proof.md#mistakes-in-the-monthly-replay).

## Who managed the seller when the sale was made?

A table that overwrites itself can only name today's manager. `dim_account` keeps one row per version of an account, and each item in `fct_order_items` points to the version that was valid at the moment of the purchase.

**The managers are synthetic. The revenue is real.** From [revenue_by_account_manager.sql](../dbt/analyses/revenue_by_account_manager.sql), on the replayed database:

| Account manager | Revenue at the time of sale, BRL | Revenue by current owner, BRL | Difference |
|---|---|---|---|
| Ana Lima | 2,378,003.33 | 2,726,435.90 | +348,432.57 |
| Bruno Costa | 2,161,603.72 | 2,297,747.65 | +136,143.93 |
| Carla Dias | 2,979,891.73 | 2,949,199.03 | -30,692.70 |
| Diego Rocha | 2,807,598.92 | 2,671,703.51 | -135,895.41 |
| Elisa Melo | 2,937,235.65 | 2,747,706.27 | -189,529.38 |
| Fabio Nunes | 2,471,193.68 | 2,342,734.67 | -128,459.01 |
| **Total** | **15,735,527.03** | **15,735,527.03** | **0.00** |

Both columns add up to the same revenue. By current owner, Ana Lima would be credited with BRL 348,433 more than was sold while the accounts were hers. A bonus needs the first column; planning next year's portfolios needs the second.

To query this database yourself: `make psql DB=olist_replay`. In the normal build there is one extract, so each account has one version and both columns are equal.
