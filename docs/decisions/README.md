# Decision log

One short record per significant choice. New records are added as the choice is made.

| # | Decision | Status |
|---|---|---|
| [0001](0001-postgresql-in-docker.md) | PostgreSQL in Docker as the warehouse | Accepted |
| [0002](0002-raw-layer.md) | Raw tables hold text and are loaded in replaceable batches | Accepted |
| [0003](0003-revenue-definition.md) | Revenue is item price plus freight, filtered by order status | Accepted |
| [0004](0004-google-data-studio.md) | Google Data Studio reads exported mart tables | Proposed |
| [0005](0005-uv-environment.md) | uv manages Python; only Postgres runs in Docker | Accepted |
| [0006](0006-dbt-core-v1.md) | dbt Core v1, not v2 | Accepted |
| [0007](0007-two-fact-tables.md) | Two fact tables, with the revenue flag on both | Accepted |
| [0008](0008-rfm-segments.md) | RFM segments split one-time from repeat customers | Accepted |
| [0009](0009-late-from-the-next-day.md) | An order is late from the day after the promised date | Accepted |
| [0010](0010-dashboards-as-code.md) | Metabase dashboards are built by a script | Accepted |
| [0011](0011-revenue-at-risk.md) | Revenue at risk, and ranking sellers by what can be recovered | Accepted |
| [0012](0012-synthetic-crm.md) | CRM conversions are real purchases, and channels are assigned at random | Accepted |
| [0013](0013-power-bi-from-files.md) | Power BI reads exported files, not the database | Accepted |
| [0014](0014-ci-builds-everything-on-made-up-data.md) | CI builds the whole project on made-up data | Accepted |
| [0015](0015-rules-in-the-marts-only.md) | Business rules live in the marts, and the marts are a contract | Accepted |
| [0016](0016-incremental-facts-by-order.md) | Both facts are updated by whole order | Accepted |
| [0017](0017-snapshot-for-account-history.md) | Account history comes from a dbt snapshot | Accepted |
| [0018](0018-other-dimensions-type-1.md) | The other dimensions keep only the current state | Accepted |
| [0019](0019-sums-and-one-index-for-slow-queries.md) | Two changes for the slow queries, and no more | Accepted |
| [0020](0020-access-rules-in-the-database.md) | Access rules live in the database | Accepted |
| [0021](0021-no-streaming-no-cluster.md) | No Kafka, no Spark, no streaming | Accepted |
