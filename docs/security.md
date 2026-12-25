# Who can read what

Each regional team reads only the orders delivered in its own region. Head office reads everything. PostgreSQL applies the rule, so it holds in every tool that connects with a team's own role: Metabase, a notebook or a SQL prompt.

The teams and their addresses are made up. The orders are real.

```
make check-security
```

This signs in as each role, tries what it should and should not be able to do, and writes the results below.

## The rule

- **The region is the one of the delivery address.** Logistics, reviews and tickets all concern the customer's side of an order. A seller in São Paulo therefore appears in the figures of every region it ships to.
- **One list decides.** [security_user_region.csv](../dbt/seeds/security_user_region.csv) has one line per user and region. PostgreSQL and Power BI both read it. [state_regions.csv](../dbt/seeds/state_regions.csv) maps the 27 federative units to the five official regions.
- **A mart is closed until someone opens it.** In dbt, a new mart can only be read by head office. Its model must open it to the regional teams.

| Tables | Regional teams | Head office |
|---|---|---|
| `fct_orders`, `fct_order_items`, `fct_seller_orders`, `fct_category_orders`, `fct_support_tickets`, `dim_customer` | Rows of their own region | All rows |
| `dim_date`, `dim_product`, `dim_geography`, `dim_state` | All rows: nothing in them is regional | All rows |
| `security_user_region` | Their own line | Its own lines |
| The other marts, such as `seller_scorecard` | No access: they add up all regions | All rows |
| Raw data, staging, intermediate, snapshots | No access | No access |

## How it works

1. Before each build, dbt creates two groups of rights, `marts_regional` and `marts_all`. Loading the list of users creates one login per database role.
2. After building a table that is split by region, dbt switches on row-level security and adds the policy. A rebuilt table loses its policy, so this happens every time.
3. The policy keeps a row when its state is in the list that `marts.my_states()` returns for the connected user. PostgreSQL reads that list once per query.

The code is in [security.sql](../dbt/macros/security.sql). If a table is ever built without its rule, the dbt test `every_mart_has_an_access_rule` stops the build.

## Results

<!-- results -->
**Rows that each role can read.** The regions add up to the head office, which sees everything.

| Table | `central_west_team` | `northeast_team` | `north_team` | `southeast_team` | `south_team` | `head_office` | Regions added up | Whole table |
|---|---|---|---|---|---|---|---|---|
| `fct_orders` | 5,782 | 9,394 | 1,851 | 68,266 | 14,148 | 99,441 | 99,441 | 99,441 |
| `fct_order_items` | 6,613 | 10,409 | 2,064 | 77,413 | 16,151 | 112,650 | 112,650 | 112,650 |
| `fct_seller_orders` | 5,827 | 9,421 | 1,858 | 68,658 | 14,246 | 100,010 | 100,010 | 100,010 |
| `fct_category_orders` | 5,790 | 9,387 | 1,847 | 68,274 | 14,172 | 99,470 | 99,470 | 99,470 |
| `fct_support_tickets` | 444 | 846 | 163 | 4,881 | 936 | 7,270 | 7,270 | 7,270 |
| `dim_customer` | 5,590 | 9,133 | 1,794 | 65,893 | 13,686 | 96,096 | 96,096 | 96,096 |

**KPIs, as each role gets them.** Every value equals a reference query on the staging views, filtered by hand.

| KPI | `central_west_team` | `northeast_team` | `north_team` | `southeast_team` | `south_team` | `head_office` |
|---|---|---|---|---|---|---|
| Revenue (GMV) | 1,013,752.38 | 1,872,583.31 | 409,725.36 | 10,159,955.08 | 2,279,510.90 | 15,735,527.03 |
| Orders | 5,728 | 9,305 | 1,834 | 67,337 | 13,998 | 98,202 |
| Average order value | 176.98 | 201.24 | 223.41 | 150.88 | 162.85 | 160.24 |
| Revenue at risk | 187,632.16 | 469,345.27 | 88,861.28 | 1,836,601.99 | 388,115.67 | 2,970,556.37 |
| Average review score | 4.0682 | 3.8959 | 3.9591 | 4.1073 | 4.1348 | 4.0863 |
| Late-delivery rate | 0.0653 | 0.1272 | 0.0857 | 0.0612 | 0.0590 | 0.0677 |
| Cancellation rate | 0.0092 | 0.0095 | 0.0092 | 0.0136 | 0.0105 | 0.0124 |
| Repeat-purchase rate | 0.0301 | 0.0242 | 0.0275 | 0.0316 | 0.0294 | 0.0304 |

**What the regional roles cannot do.** Each of them was refused all of this:

- Read any of the 48 other tables and views: raw data, staging, intermediate, snapshots, and the marts that add up all regions.
- Change data, add a region to its own name, switch the policy off, or become the owner.

**Metabase**, connected as `south_team`: revenue 2,279,510.90 and 13,998 orders, the same as above. The seller scorecard answers `permission denied for table seller_scorecard`.
<!-- end of results -->

The check can fail: `make prove` opens a table too wide, opens the seller scorecard, and takes a region away from head office. It notices [all three](test_proof.md#mistakes-in-who-can-read-what).

## The same rule in Power BI

The Power BI file holds a copy of the data, so the PostgreSQL policies cannot protect it. A role in the file applies the same list instead: [step 8 of the guide](../powerbi/README.md#8-limit-each-team-to-its-region). **It is not checked in Power BI yet.** The KPI table above holds the values it must show.

Anyone who can edit the `.pbix` file sees all of it. Roles only limit people who open the published report.

## The same rule in Metabase

Limiting rows by Metabase user is only [in its paid plans](https://www.metabase.com/docs/latest/permissions/row-and-column-security). The free version uses one database role per connection. `make check-security` adds a connection that signs in as `south_team`, called **Olist warehouse, as south_team**. Open it under **Browse > Databases** to see the marts as the South team does.

The five dashboards keep their own connection, with all rows. They are for head office.

## Limits

- **A customer belongs to the region of their latest order.** 39 of 96,096 people ordered to more than one state. The regional totals of `dim_customer` therefore differ from those of the orders, by BRL 1,883 at most.
- **`dbt` and the administrator see everything.** PostgreSQL never restricts superusers, and restricts the owner of a table only on request.
- **The passwords are not secret.** They are in this repository, and protect a database that only accepts connections from the same computer. A real one would need a password per person, kept outside the code.
- **Taking someone off the list hides the regional tables from them at the next build.** Their login still exists and can read the reference tables, and the other marts if it belonged to head office. Remove it with `drop role`.
