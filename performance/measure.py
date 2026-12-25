"""Time the dashboard queries before and after each change. Writes docs/performance_check.md.

Run with `make performance`, after `make build` and `make dashboards`. Takes two to three minutes.

1. Every dashboard query, with the marts as tables and as views.
2. Three slow queries before and after a change. Indexes are added and dropped inside transactions that
   are rolled back, so the warehouse stays as it was. Dashboards wait a few seconds meanwhile.
3. The same changes on ten times the data, in a separate schema that is dropped at the end.
4. The cost of row-level security.

docs/performance.md explains what was kept and why.
"""

import json
import os
import re
import subprocess
import time
from pathlib import Path
from statistics import median

import psycopg

from metabase.client import connect
from metabase.provision import COLLECTION, find

ROOT = Path(__file__).resolve().parent.parent
QUERIES, REPORT = ROOT / "performance" / "queries", ROOT / "docs" / "performance_check.md"
VIEWS, SCALE, COPIES = "performance_views", "performance_scale", 10

# The column list of the index declared in fct_orders.sql.
CONFIG = (ROOT / "dbt" / "models" / "marts" / "fct_orders.sql").read_text(encoding="utf-8")
COLUMNS = ", ".join(re.findall(r"'(\w+)'", re.search(r"indexes=\[\{'columns': \[(.+?)\]", CONFIG)[1]))
WIDE_INDEX = f"create index on marts.fct_orders ({COLUMNS})"
ITEM_INDEX = "create index on marts.fct_order_items (delivery_state, freight_ratio)"

# Query: [(variant, SQL file, change made first)]. The index of the project is dropped before each variant.
EXPERIMENTS = {
    "Freight in the 20 categories with the most items": [
        ("Before: join items to products", "freight_by_category_before", None),
        ("**Kept:** read the sums from `fct_category_orders`", "freight_by_category_after", None),
    ],
    "Revenue per month": [
        ("Before: no index", "revenue_per_month", None),
        ("Index on `purchase_date` alone", "revenue_per_month", "create index on marts.fct_orders (purchase_date)"),
        ("**Kept:** index that holds every column of the monthly charts", "revenue_per_month", WIDE_INDEX),
    ],
    "Freight ratio by state": [
        ("Before: read every item", "freight_by_state_before", None),
        ("Index on `delivery_state, freight_ratio`", "freight_by_state_before", ITEM_INDEX),
        ("**Kept:** read the sums from `fct_category_orders`", "freight_by_state_after", None),
    ],
}
SOUTH = "in (select state from marts.dim_state where region = 'South')"


def sql_of(name):
    return (QUERIES / f"{name}.sql").read_text(encoding="utf-8")


def run(conn, query, times, warm_up=1):
    """Milliseconds of each run, planning included, and the last plan. The first run fills the cache and is not counted."""
    found = [conn.execute(f"explain (analyze, buffers, format json) {query}").fetchone()[0][0] for _ in range(warm_up + times)][warm_up:]
    return [plan["Planning Time"] + plan["Execution Time"] for plan in found], found[-1]["Plan"]


def pages(plan):
    return plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]


def reads(plan):
    """How the plan reads its tables, such as 'Seq Scan on fct_orders'."""
    found = []
    if "Scan" in plan["Node Type"] and "Relation Name" in plan:
        found.append(f"{plan['Node Type']} on {plan['Relation Name']}")
    return found + [scan for child in plan.get("Plans", ()) for scan in reads(child)]


def drop_index(conn, schema="marts"):
    for (name,) in conn.execute("select indexname from pg_indexes where schemaname = %s and tablename = 'fct_orders'", [schema]).fetchall():
        conn.execute(f'drop index {schema}."{name}"')


def experiment(conn, variants, rounds, times, schema="marts"):
    """[(variant, times, plan, plan as text)]. The variants take turns, so a busy moment does not hit only one of them."""
    results = {name: [] for name, *_ in variants}
    for _ in range(rounds):
        for name, file, change in variants:
            query = sql_of(file).replace('"marts"', f'"{schema}"')
            with conn.transaction(force_rollback=True):
                drop_index(conn, schema)
                if change:
                    conn.execute(change.replace("marts.", f"{schema}."))
                measured, plan = run(conn, query, times)
                text = "\n".join(row[0] for row in conn.execute(f"explain (analyze, buffers) {query}"))
            results[name].append((measured, plan, text))
    return [(name, [ms for measured, _, _ in found for ms in measured], *found[-1][1:]) for name, found in results.items()]


def same_answers(conn):
    """A faster query that gives another answer is no improvement."""
    for name in ("freight_by_category", "freight_by_state"):
        before, after = ([[round(float(v), 8) if not isinstance(v, str) else v for v in row]
                          for row in conn.execute(sql_of(f"{name}_{step}"))] for step in ("before", "after"))
        if before != after:
            raise SystemExit(f"{name}: the rewritten query gives another answer.")


def dashboard_queries():
    api = connect()
    collection = find(api.get("collection"), COLLECTION)
    queries = {}
    for card in api.get(f"collection/{collection['id']}/items?limit=500&models=card")["data"]:
        native = api.post("dataset/native", api.get(f"card/{card['id']}")["dataset_query"])
        if native.get("params"):
            raise SystemExit(f"{card['name']} has parameters, which this script does not fill in.")
        queries[card["name"]] = native["query"]
    return queries


def marts_in_order():
    """(name, compiled SQL) of every mart, each after the marts it reads."""
    subprocess.run(["dbt", "--quiet", "compile", "--full-refresh"], cwd=ROOT / "dbt", check=True)
    nodes = json.loads((ROOT / "dbt" / "target" / "manifest.json").read_text(encoding="utf-8"))["nodes"]
    marts = {key: node for key, node in nodes.items() if node["resource_type"] == "model" and node["schema"] == "marts"}
    done = []
    while len(done) < len(marts):
        done += [key for key, node in marts.items() if key not in done
                 and all(parent in done for parent in node["depends_on"]["nodes"] if parent in marts)]
    return [(marts[key]["name"], marts[key]["compiled_code"]) for key in done]


def as_schema(query, names, schema):
    return re.sub(rf'"marts"\."({"|".join(names)})"', rf'"{schema}"."\1"', query)


def compare_views(conn, queries):
    """Build every mart as a table and as a view, then time the dashboard queries on both."""
    marts = marts_in_order()
    names = [name for name, _ in marts]
    build = {}
    try:
        for kind in ("table", "view"):
            conn.execute(f"drop schema if exists {VIEWS} cascade")
            conn.execute(f"create schema {VIEWS}")
            started = time.monotonic()
            for name, code in marts:
                conn.execute(f'create {kind} {VIEWS}."{name}" as {as_schema(code, names, VIEWS)}')
                if kind == "table":
                    conn.execute(f'analyze {VIEWS}."{name}"')
            build[kind] = time.monotonic() - started
        rows = []
        for name, query in queries.items():
            table, plan = run(conn, query, 7)
            view, _ = run(conn, as_schema(query, names, VIEWS), 1, warm_up=0)
            rows.append((name, median(table), pages(plan), median(view)))
    finally:
        conn.execute(f"drop schema if exists {VIEWS} cascade")
    return names, build, sorted(rows, key=lambda row: -row[1])


def scale_test(conn):
    """Ten copies of the tables that the experiments read. Each copy has its own order numbers."""
    try:
        conn.execute(f"drop schema if exists {SCALE} cascade")
        conn.execute(f"create schema {SCALE}")
        for table in ("fct_orders", "fct_order_items", "fct_category_orders"):
            columns = [row[0] for row in conn.execute(
                "select column_name from information_schema.columns where table_schema = 'marts' and table_name = %s order by ordinal_position", [table])]
            chosen = ", ".join("order_id || '-' || copy as order_id" if column == "order_id" else column for column in columns)
            conn.execute(f"create table {SCALE}.{table} as select {chosen} from marts.{table} cross join generate_series(1, {COPIES}) as copy")
        for table in ("dim_date", "dim_product"):
            conn.execute(f"create table {SCALE}.{table} as select * from marts.{table}")
        for table in ("fct_orders", "fct_order_items", "fct_category_orders", "dim_date", "dim_product"):
            conn.execute(f"vacuum analyze {SCALE}.{table}")
        return {name: experiment(conn, variants, 1, 5, SCALE) for name, variants in EXPERIMENTS.items()}
    finally:
        conn.execute(f"drop schema if exists {SCALE} cascade")


def security_cost(conn):
    """The same query as the owner with a filter written by hand, and as a regional role."""
    query = sql_of("revenue_per_month")
    by_hand = query.replace("WHERE\n", f'WHERE\n  "marts"."fct_orders"."delivery_state" {SOUTH} AND\n')
    found = {"Owner, filter written in the query": [], "`south_team`, filter added by the policy": []}
    for _ in range(3):
        for (name, times), (role, text) in zip(found.items(), ((None, by_hand), ("south_team", query))):
            with conn.transaction(force_rollback=True):
                if role:
                    conn.execute(f"set local role {role}")
                times += run(conn, text, 7)[0]
    return found


def result_table(experiments):
    lines = ["| Query | Variant | Median, ms | Fastest to slowest, ms | Pages read | How the tables are read |", "|---|---|---|---|---|---|"]
    for name, results in experiments.items():
        for variant, times, plan, _ in results:
            lines.append(f"| {name} | {variant} | {median(times):.1f} | {min(times):.1f} to {max(times):.1f} | {pages(plan):,} | {', '.join(reads(plan))} |")
    return lines


def main():
    with psycopg.connect(
        host=os.environ.get("PGHOST", "127.0.0.1"), port=os.environ.get("PGPORT", "5432"), user=os.environ.get("PGUSER", "olist"),
        password=os.environ.get("PGPASSWORD", "olist"), dbname=os.environ.get("PGDATABASE", "olist"), autocommit=True,
    ) as conn:
        same_answers(conn)
        for schema in ("marts", "staging"):
            for (table,) in conn.execute("select tablename from pg_tables where schemaname = %s", [schema]).fetchall():
                conn.execute(f'vacuum analyze {schema}."{table}"')
        experiments = {name: experiment(conn, variants, 3, 7) for name, variants in EXPERIMENTS.items()}
        print("Experiments done", flush=True)
        names, build, dashboard = compare_views(conn, dashboard_queries())
        print("Tables and views compared", flush=True)
        scaled = scale_test(conn)
        cost = security_cost(conn)
        server = conn.execute("show server_version").fetchone()[0].split()[0]

    tables, views = sum(row[1] for row in dashboard), sum(row[3] for row in dashboard)
    lines = [
        "# Performance: the measurements", "",
        f"Written by `make performance`. Do not edit by hand. PostgreSQL {server}, {os.cpu_count()} processor cores. "
        "[performance.md](performance.md) says what was changed and why.", "",
        "Times are planning plus execution, from `EXPLAIN (ANALYZE, BUFFERS)`. A page is 8 kB.", "",
        "## Before and after", "", "Median of 21 runs, in three rounds.", "", *result_table(experiments), "",
        f"## The same on {COPIES} times the data", "",
        f"**A scale test, not real data:** every order was copied {COPIES} times. Median of 5 runs.", "", *result_table(scaled), "",
        "## The marts as tables or as views", "",
        "| | Tables | Views |", "|---|---|---|",
        f"| Build all {len(names)} marts | {build['table']:.1f} s | {build['view']:.1f} s |",
        f"| Run all {len(dashboard)} dashboard queries once | {tables / 1000:.1f} s | {views / 1000:.1f} s |",
        f"| Slowest query | {max(r[1] for r in dashboard):.0f} ms | {max(r[3] for r in dashboard):,.0f} ms |", "",
        "## The cost of row-level security", "", "*Revenue per month*, for the South region. Median of 21 runs.", "",
        "| | Median, ms |", "|---|---|", *(f"| {name} | {median(times):.1f} |" for name, times in cost.items()), "",
        "## Every dashboard query", "", "After the changes, slowest first. Tables: median of 7 runs. Views: one run.", "",
        "| Query | Tables, ms | Pages read | Views, ms |", "|---|---|---|---|",
        *(f"| {name} | {table:.1f} | {read:,} | {view:,.0f} |" for name, table, read, view in dashboard), "",
        "## Query plans", "",
        "The queries are in [performance/queries](../performance/queries), as Metabase writes them.", "",
    ]
    for name, results in experiments.items():
        for variant, _, _, text in results:
            title = f"{name}. {variant}".replace("**", "").replace("`", "")
            lines += ["<details>", f"<summary>{title}</summary>", "", "```", text, "```", "", "</details>", ""]
    REPORT.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
    print(f"{len(dashboard)} dashboard queries and {sum(map(len, EXPERIMENTS.values()))} variants measured. Report: {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
