# Olist BI & CRM

A BI project on real Brazilian marketplace orders: where are customers and revenue being lost, and what should be fixed first?

**Short answer:** 18.9% of revenue comes with a late delivery or a bad review. Fix deliveries to Rio de Janeiro in peak months first, then 20 sellers. The full answers are in [findings and recommendations](docs/findings.md).

![Executive overview dashboard](docs/screenshots/executive_overview.png)

**Progress:** the project is complete on the real data, with a synthetic CRM layer on top. The Power BI page comes next.

**Real and synthetic data:** orders, sellers, customers and reviews are real. Campaigns, support tickets and seller deals are [invented](docs/crm_generation_assumptions.md) to show the method, and every chart that uses them says so.

## Set up

You need three tools:
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), which runs the Postgres database.
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the right Python version and the packages. On a Mac: `brew install uv`.
- `make`. On a Mac: `xcode-select --install`.

Then, with Docker Desktop running:

1. Run `make setup`. It creates the Python environment in `.venv` from `uv.lock`.
2. Run `make download`. It fetches the nine CSV files of the [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) into `data/raw/`.
3. Run `make build`. It starts Postgres, loads the files, generates the synthetic CRM data, then builds and tests the data model.
4. Run `make dashboards`. It starts Metabase and builds the five dashboards. The first time, it downloads about 850 MB and takes a few minutes.
5. Open [localhost:3000](http://localhost:3000) and sign in with `admin@olist.example` and `olist-local-1`. The dashboards are under **Olist dashboards**.

Three warnings at the end of `make build` are expected: they are [known oddities in the source](docs/data_notes.md).

If port 5432 is already in use, copy `.env.example` to `.env` and change `POSTGRES_PORT`. For port 3000, change `METABASE_PORT`.

| Command | What it does |
|---|---|
| `make crm` | Generates the synthetic CRM data again and loads it |
| `make model` | Rebuilds and tests the dbt models, without reloading the CSVs |
| `make check-dashboards` | Compares the dashboards with reference SQL and writes `docs/dashboard_check.md` |
| `make docs` | Opens the dbt documentation, with every table, column and KPI |
| `make check` | Compares the loaded data with the project brief and writes `docs/download_check.md` |
| `make test` | Tests the loader and the CRM generator on made-up data, in a separate database |
| `make psql` | Opens a SQL prompt |
| `make down` | Stops Postgres and Metabase, and keeps the data |
| `make reset` | Stops both and **deletes** the loaded data and everything in Metabase |

To run a tool directly, put `uv run` in front of it, for example `cd dbt && uv run dbt build --select fct_orders`. To add a package, use `uv add`.

## Data model

| Schema | What it holds |
|---|---|
| `raw` | The CSV files as text. Tables starting with `crm_` are synthetic |
| `staging` | One view per file: renamed and cast |
| `intermediate` | Joins, totals per order, and the KPI rules |
| `marts` | What the dashboards read: `fct_orders`, `fct_order_items`, `dim_customer`, `dim_seller`, `dim_product`, `dim_date`, `dim_geography`, plus `fct_seller_orders`, `fct_category_orders` and `seller_scorecard` for ratings by seller and category. Synthetic: `dim_account`, `dim_campaign`, `fct_campaign_touches`, `fct_support_tickets`, `fct_opportunities`, `campaign_scorecard`, and the contact columns of `dim_customer` |

## Dashboards

| Page | For | Questions |
|---|---|---|
| [Executive overview](docs/screenshots/executive_overview.png) | Head of Marketplace Operations | 1, 3, 5, 6 |
| [Delivery performance](docs/screenshots/delivery_performance.png) | Logistics lead | 1, 2 |
| [Category performance](docs/screenshots/category_performance.png) | Category managers | 4, 8 |
| [Seller scorecard](docs/screenshots/seller_scorecard.png) | Seller success team | 7 |
| [Customers & CRM, synthetic data](docs/screenshots/customers_crm.png) | CRM and marketing lead | 9, 10 |

They are described in `metabase/dashboards.py`, and `make dashboards` rebuilds them. Changes made to these five in Metabase are overwritten, so copy one if you want to experiment.

## Data licence

Kaggle lists the Olist dataset under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): credit Olist, no commercial use, share adaptations under the same licence. The files are not stored in this repository.

## Documents

- [Findings and recommendations](docs/findings.md), with the queries in `dbt/analyses`
- [How the synthetic CRM data is made](docs/crm_generation_assumptions.md)
- [Business requirements](docs/business_requirements.md)
- [What the data check found](docs/data_notes.md), with the [full output](docs/download_check.md)
- [Data validation](docs/data_validation.md): row counts, revenue reconciliation and KPI values
- [Dashboard check](docs/dashboard_check.md): every dashboard KPI against reference SQL
- [Decision log](docs/decisions/README.md)
