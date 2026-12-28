# Olist BI & CRM

[![CI](https://github.com/BAnaMariaB/olist-E-comerce/actions/workflows/ci.yml/badge.svg)](https://github.com/BAnaMariaB/olist-E-comerce/actions/workflows/ci.yml)

A BI project on about 100,000 real orders from Olist, a Brazilian marketplace. It goes from raw files to a tested data model, dashboards and a recommendation.

The scenario is fictional: review scores are slipping, few customers come back, and the Head of Marketplace Operations asks **"Where are we losing customers and revenue, and what should we fix first?"**

## The answer

**18.9% of revenue, BRL 2.97 million of 15.74 million, comes from orders that arrived late or were scored 1 or 2.** I call this revenue at risk. In order of priority:

1. **Protect deliveries in peak months, starting with Rio de Janeiro.** Late orders score 2.27 on average, against 4.29 for orders on time. Rio receives 13% of deliveries but 23% of the late ones.
2. **Coach 20 sellers.** They bring in 9.9% of revenue, but hold about half of what could be recovered from the 586 active sellers with enough orders to rank.
3. **Keep the retention budget small and test it.** Only 3.0% of customers buy again, and nothing measured here sets them clearly apart.

The [findings](docs/findings.md) answer ten business questions, each with a number and an action. A five-slide readout for the steering committee sums them up, in [English](docs/slides/steering_committee_en.pdf) and [French](docs/slides/steering_committee_fr.pdf).

![Executive overview dashboard in Metabase](docs/screenshots/executive_overview.png)

**Status:** the warehouse, the five Metabase dashboards, the findings, the slides, the SQL showcase and the [Power BI version](#dashboards) of the executive overview are done. Still open: the Power BI file does not limit each team to its region yet, as the database does.

**Real and synthetic data:** orders, sellers, customers and reviews are real. Campaigns, support tickets and seller deals are [invented](docs/crm_generation_assumptions.md) to show the method. Every chart that uses them says so, and none of the results above do.

## Architecture

```mermaid
flowchart TB
    csv["9 Olist CSV files, loaded with Python"] --> pg
    crm["Synthetic CRM data, generated with Python<br/>around the real orders"] --> pg

    subgraph pg["PostgreSQL in Docker, modelled with dbt"]
        raw["raw: text, as received"] --> staging["staging: renamed and cast"]
        staging --> intermediate["intermediate: joins and KPI rules"]
        intermediate --> marts["marts: facts and dimensions"]
    end

    marts --> metabase["Metabase<br/>5 dashboards"]
    marts -->|Parquet export| powerbi["Power BI<br/>executive overview"]
    marts --> sql["Findings and<br/>SQL showcase"]
```

Every rule on order status or dates is written once, in dbt. The dashboards only sum, count, average and divide, so two tools cannot disagree on what "late" means.

## Set up

You need three tools:
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), which runs Postgres and Metabase.
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the right Python version and the packages. On a Mac: `brew install uv`.
- `make`. On a Mac: `xcode-select --install`.

With Docker Desktop running, the last line below does everything:

```
git clone https://github.com/BAnaMariaB/olist-E-comerce.git
cd olist-E-comerce
make setup download build dashboards
```

Then open [localhost:3000](http://localhost:3000) and sign in with `admin@olist.example` and `olist-local-1`. This login exists only on your computer. The dashboards are under **Olist dashboards**.

| Step | What it does |
|---|---|
| `make setup` | Creates the Python environment in `.venv` from `uv.lock` |
| `make download` | Fetches the nine CSV files (about 45 MB) from Kaggle into `data/raw/` |
| `make build` | Starts Postgres, loads the files, generates the synthetic CRM data, then builds and tests the data model |
| `make dashboards` | Starts Metabase and builds the five dashboards. The first time, it downloads about 850 MB |

Four warnings at the end of `make build` are expected: they are [known oddities in the source](docs/data_validation.md#tests).

If port 5432 or 3000 is already in use, copy `.env.example` to `.env` and change `POSTGRES_PORT` or `METABASE_PORT`.

<details>
<summary>Other commands</summary>

| Command | What it does |
|---|---|
| `make crm` | Generates the synthetic CRM data again and loads it |
| `make model` | Rebuilds and tests the dbt models, without reloading the CSVs |
| `make check-dashboards` | Compares Metabase, Power BI and reference SQL, and writes `docs/dashboard_check.md` and `docs/kpi_reconciliation.md` |
| `make check-security` | Signs in as each regional role, checks what it can read, and writes the results in `docs/security.md`. Needs `make dashboards` first |
| `make performance` | Times the dashboard queries before and after each change, and writes `docs/performance_check.md`. Takes two to three minutes |
| `make docs` | Opens the dbt documentation, with every table, column and KPI |
| `make check` | Compares the loaded data with what was expected and writes `docs/download_check.md` |
| `make test` | Tests the loader and the CRM generator on made-up data, in a separate database |
| `make ci` | Runs the same checks as GitHub, on made-up data in a separate database |
| `make prove` | Does the same, then breaks the project on purpose to check that every test can fail. Takes a few minutes |
| `make replay` | Replays the data month by month in a separate database, and checks the result. Takes about 6 minutes |
| `make psql` | Opens a SQL prompt. `make psql DB=olist_replay` opens the replayed data |
| `make down` | Stops Postgres and Metabase, and keeps the data |
| `make reset` | Stops both and **deletes** the loaded data and everything in Metabase |

To run a tool directly, put `uv run` in front of it, for example `cd dbt && uv run dbt build --select fct_orders`.

</details>

## Dashboards

| Page | For | Questions it answers |
|---|---|---|
| [Executive overview](docs/screenshots/executive_overview.png) | Head of Marketplace Operations | Is growth coming from more orders or bigger ones? When do scores drop? |
| [Delivery performance](docs/screenshots/delivery_performance.png) | Logistics lead | Which states are late, and on which leg? |
| [Category performance](docs/screenshots/category_performance.png) | Category managers | Which categories earn, and which disappoint? |
| [Seller scorecard](docs/screenshots/seller_scorecard.png) | Seller success team | Which 20 sellers should be coached first? |
| [Customers & CRM, synthetic data](docs/screenshots/customers_crm.png) | CRM and marketing lead | Which channel converts best? Do late support answers matter? |

| Delivery performance | Seller scorecard |
|---|---|
| ![Delivery performance dashboard](docs/screenshots/delivery_performance.png) | ![Seller scorecard dashboard](docs/screenshots/seller_scorecard.png) |

### The same overview in Power BI

![Executive overview page in Power BI Desktop](docs/screenshots/powerbi_executive_overview.png)

It has the same eight KPIs and filters as the Metabase page, and [the numbers match](docs/powerbi_check.md). The screenshot uses French number formats, and the two charts at the bottom scroll to show all seven customer segments. The `.pbix` file is not in the repository, because it holds a copy of the data. The [guide](powerbi/README.md) explains how to rebuild it.

### Changing the Metabase dashboards

The Metabase dashboards are code, in `metabase/dashboards.py`. Running `make dashboards` again overwrites changes made to them in Metabase, so copy one to experiment.

## Data model

Products and sellers belong to an item; delivery, reviews and payments belong to the whole order. Two fact tables keep them apart, so an order with five items does not count its review five times.

| Tables in `marts` | One row per |
|---|---|
| `fct_orders` | Order: status, delivery, review, payment, revenue |
| `fct_order_items` | Item: price, freight, product, seller |
| `fct_seller_orders`, `fct_category_orders` | Order and seller, or order and category, for ratings |
| `seller_scorecard` | Seller, with what could be recovered |
| `dim_customer`, `dim_seller`, `dim_product`, `dim_date`, `dim_geography`, `dim_state` | Customer, seller, product, day, zip code, state with its region |
| `security_user_region` | User and region they may see |
| Synthetic: `fct_campaign_touches`, `fct_support_tickets`, `fct_opportunities`, `campaign_scorecard`, `dim_account`, `dim_campaign` | Touch, ticket, deal, campaign, version of a seller account, campaign |

### Who can see what

Five regional teams each read only the orders delivered in their region, and head office reads everything. PostgreSQL applies the rule with [row-level security](docs/security.md), so it holds in every tool that connects as one of the teams. The teams are made up.

### When the data changes

Olist is one export, so nothing in it changes. `make replay` delivers it again in 26 monthly batches, in a separate database: orders come back when they are shipped or delivered, reviews arrive after their orders, and seller accounts change manager. A full rebuild takes less than a minute at this volume, so the replay is there to prove the results stay right, not to save time.

- The two fact tables only recalculate the orders that a batch touches.
- `dim_account` keeps every version of a synthetic seller account, and each item points to the version valid at the purchase. "Who managed this seller at the time?" and "who manages it now?" are [two different answers](docs/monthly_replay.md#who-managed-the-seller-when-the-sale-was-made).

The source does not say when a row became known, so I had to assume it:

- Orders, items, payments and customers arrive in the month of the purchase. An order comes back in each month in which it was approved, shipped or delivered.
- Reviews arrive in the month they were created, never before their order.
- Canceled orders are known to be canceled from the start, because Olist gives no cancellation date.
- Products, sellers and zip codes arrive once, with the first batch.

The [replay page](docs/monthly_replay.md#when-does-each-row-arrive) explains each one and its limits.

## Can the numbers be trusted?

- **Revenue matches the raw files to the cent:** BRL 15,735,527.03, tested at every build.
- **The BI tools agree:** [8 KPIs in Metabase, Power BI and reference SQL](docs/kpi_reconciliation.md) that does not read the marts, 24 of 24 values equal.
- **316 dbt tests:** 312 pass and 4 give a warning, each [explained](docs/data_validation.md#tests).
- **The numbers hold when data changes:** the same orders [delivered in 26 monthly batches](docs/monthly_replay.md) end in exactly the same rows as one full build. Loading a month twice changes nothing.
- **Every test can fail:** a script [breaks the project in 38 ways](docs/test_proof.md) and checks that each test reacts. [One mistake in detail](docs/test_failure.md): one deleted `distinct on` would have turned BRL 15.7 million into 39.5 million.
- **Each regional role reads its own region and nothing else:** [checked by signing in as each one](docs/security.md#results). The regions add up to the total.
- **Every pull request is checked** on GitHub: SQL style, the full build on made-up data, the access of each role, two batches against a full rebuild, and the proof above. A run takes about two and a half minutes.
- **Two revenue figures, one explanation:** payments show BRL 273,345 more than items, and [99% of the gap](docs/kpi_reconciliation.md#2-items-or-payments-which-revenue-is-right) is canceled or unavailable orders.

## Known limits

- **No profit or margin.** Olist publishes no costs. Revenue here is what customers paid for items and freight, not Olist's own income.
- **No web traffic**, so nothing on visitors or abandoned baskets. Forecasting and real-time refresh are out of scope.
- **The data shows what goes together, not what causes what.** Revenue at risk is not lost revenue either: these orders were paid.
- **An order with several sellers counts against each of them**, because the data does not say who caused the problem.
- **The CRM results say nothing about Olist.** They come from invented data.
- **The data is a fixed export, from 2016 to 2018.** Trend charts run from January 2017 to August 2018, because the other months hold too few orders.
- **It runs on one computer.** PostgreSQL in Docker keeps it free to rebuild, but it does not show work with a cloud warehouse.

## What I would change next

1. **Run the monthly replay from a scheduler** such as Airflow, so that a failed month can be retried on its own.
2. **Give each regional team its own dashboards**, connected with the team's database role. Today only the connection exists.

## Documents

| Document | What it covers |
|---|---|
| [Business requirements](docs/business_requirements.md) | Stakeholders, KPI definitions, scope, and the assumptions made |
| [Findings and recommendations](docs/findings.md) | One finding, one number and one action per question, with the queries in [dbt/analyses](dbt/analyses) |
| Steering committee slides, [English](docs/slides/steering_committee_en.pdf) and [French](docs/slides/steering_committee_fr.pdf) | The answer, the evidence and three decisions to take, in five slides |
| [SQL showcase](sql_showcase/README.md) | Ten annotated queries: window functions, cohorts, gaps and islands |
| [Data notes](docs/data_notes.md) | What is odd in the source, and how the model handles it |
| [Data validation](docs/data_validation.md) | Row counts, revenue reconciliation, KPI values and tests |
| [KPI reconciliation](docs/kpi_reconciliation.md) | The same KPIs in three tools, and why items and payments differ |
| [Every question and measure](docs/metric_inventory.md) | What each chart calculates, with no business rule in it |
| [Monthly replay](docs/monthly_replay.md) | How 26 monthly batches are made and checked, and who managed a seller at the time of a sale |
| [Access per region](docs/security.md) | Who can read what, how PostgreSQL enforces it, and the test results |
| [Performance note](docs/performance.md) | The slowest dashboard queries before and after, and what did not help |
| [Decision log](docs/decisions/README.md) | 21 choices, each with the alternatives rejected |
| [Synthetic CRM data](docs/crm_generation_assumptions.md) | Every rule and rate behind the invented data |
| [Power BI guide](powerbi/README.md) | How to rebuild the executive overview in Power BI Desktop |

## Data licence

Kaggle lists the [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): credit Olist, no commercial use, share adaptations under the same licence. `make download` fetches the files from Kaggle.
