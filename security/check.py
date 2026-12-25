"""Check that each regional role reads its own region and nothing else. Stops with an error if not.

Run with: uv run python -m security.check [--report]
Every role signs in with its own password, because the owner of a table is never restricted by its policies.
The expected values come from the owner's connection: rows filtered by hand, and KPIs from the staging views.
--report also asks Metabase, connected as one regional role, and writes the results in docs/security.md.
"""

import argparse
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg
from psycopg import sql

from metabase.check import REFERENCES, REPEAT_IN_STATE, TEST_STATE

REPORT = Path(__file__).resolve().parent.parent / "docs" / "security.md"
PASSWORD = os.environ.get("ROLE_PASSWORD") or "olist-local-1"

# Tables split by region, and the column with the state of the customer.
SPLIT = {"fct_orders": "delivery_state", "fct_order_items": "delivery_state", "fct_seller_orders": "delivery_state",
         "fct_category_orders": "delivery_state", "fct_support_tickets": "delivery_state", "dim_customer": "state"}
SHARED = {"dim_date", "dim_product", "dim_geography", "dim_state"}
USERS = "security_user_region"

# The KPIs of the Power BI page, from the marts, as the role sees them.
KPIS = {
    "Revenue (GMV)": ("select sum(revenue) from marts.fct_orders", 2),
    "Orders": ("select sum(is_revenue_status) from marts.fct_orders", 0),
    "Average order value": ("select sum(revenue) / sum(is_revenue_status) from marts.fct_orders", 2),
    "Revenue at risk": ("select sum(revenue_at_risk) from marts.fct_seller_orders", 2),
    "Average review score": ("select avg(review_score) from marts.fct_orders", 4),
    "Late-delivery rate": ("select sum(is_late)::numeric / sum(is_delivered_with_dates) from marts.fct_orders", 4),
    "Cancellation rate": ("select avg(is_canceled) from marts.fct_orders", 4),
    "Repeat-purchase rate": ("select sum(is_repeat)::numeric / sum(has_purchased) from marts.dim_customer", 4),
}
METABASE_ROLE = "south_team"


def connect(user=None):
    return psycopg.connect(
        host=os.environ.get("PGHOST", "127.0.0.1"), port=os.environ.get("PGPORT", "5432"), dbname=os.environ.get("PGDATABASE", "olist"),
        user=user or os.environ.get("PGUSER", "olist"), password=PASSWORD if user else os.environ.get("PGPASSWORD", "olist"), autocommit=True)


def value(conn, query, parameters=None):
    return conn.execute(query, parameters).fetchone()[0]


def refused(conn, query):
    try:
        conn.execute(query)
    except psycopg.errors.InsufficientPrivilege:
        return True
    return False


def summary(conn, table, column, states=None):
    """Row count and a fingerprint of the rows, of all visible rows or of those in the given states."""
    query = sql.SQL("select count(*), sum(hashtextextended(t::text, 0)::numeric) from {} t").format(sql.Identifier("marts", table))
    if states is None:
        return conn.execute(query).fetchone()
    return conn.execute(query + sql.SQL(" where {} = any(%s)").format(sql.Identifier(column)), [states]).fetchone()


def check_role(role, group, regions, relations):
    """Return the problems found, the visible rows per table, and the KPIs as the role sees them."""
    problems = []
    with connect() as owner, connect(role) as conn:
        states = [row[0] for row in owner.execute("select state from marts.dim_state where region = any(%s)", [regions])]
        rows = {}
        for table, column in SPLIT.items():
            seen = summary(conn, table, column)
            rows[table] = seen[0]
            if seen != summary(owner, table, column, states):
                problems.append(f"{role} does not see exactly its own rows of {table}")
        # With all five regions listed, head office must see every row. This also catches a state without a region.
        if group == "marts_all":
            problems += [f"{role} does not see all of {table}" for table in SPLIT if rows[table] != summary(owner, table, None)[0]]
        if {row[0] for row in conn.execute(f"select database_role from marts.{USERS}")} != {role}:
            problems.append(f"{role} can see the regions of other users")

        # Every other table and view of the database, marts or not.
        for schema, table in relations:
            is_open = schema == "marts" and (group == "marts_all" or table in {*SPLIT, *SHARED, USERS})
            if refused(conn, sql.SQL("select 1 from {} limit 0").format(sql.Identifier(schema, table))) == is_open:
                problems.append(f"{role} {'cannot' if is_open else 'can'} read {schema}.{table}")
        for attempt in ("update marts.dim_state set region = 'South'", "alter table marts.fct_orders disable row level security",
                        f"insert into marts.{USERS} values ('x', '{role}', 'marts_all', 'North')", f"set role {owner.info.user}"):
            if not refused(conn, attempt):
                problems.append(f"{role} is allowed to: {attempt}")

        kpis = {}
        listed = ", ".join(f"'{state}'" for state in sorted(states))
        for name, (query, _) in KPIS.items():
            expected = REPEAT_IN_STATE.replace(f"= '{TEST_STATE}'", f"in ({listed})") if name == "Repeat-purchase rate" \
                else REFERENCES[name].format(state=f"and c.state in ({listed})")
            kpis[name] = value(conn, query), value(owner, expected)
            # A region without orders has no total, which some queries answer as nothing and others as zero.
            seen, wanted = (found or 0 for found in kpis[name])
            if abs(seen - wanted) > 0.000001:
                problems.append(f"{role}: {name} is {seen}, expected {wanted}")
    return problems, rows, {name: seen for name, (seen, _) in kpis.items()}


def ask_metabase():
    """Connect Metabase as one regional role, beside the normal connection, and ask it for revenue and orders."""
    from metabase.client import connect as sign_in
    from metabase.provision import find, warehouse_details

    api = sign_in()
    name = f"Olist warehouse, as {METABASE_ROLE}"
    body = {"engine": "postgres", "name": name, "details": {**warehouse_details(), "user": METABASE_ROLE, "password": PASSWORD}}
    database = find(api.get("database")["data"], name)
    database = api.put(f"database/{database['id']}", body) if database else api.post("database", body)

    def ask(query):
        return api.post("dataset", {"database": database["id"], "type": "native", "native": {"query": query}})

    revenue, orders = ask("select sum(revenue), sum(is_revenue_status) from marts.fct_orders")["data"]["rows"][0]
    try:
        ask("select * from marts.seller_scorecard")
        error = "no error"
    except RuntimeError as refusal:
        error = (re.search(r"permission denied for \w+ \w+", str(refusal)) or ["another error"])[0]
    return name, revenue, orders, error


def table(header, rows):
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header), *("| " + " | ".join(row) + " |" for row in rows)]


def write_report(roles, results, totals, relations):
    name, revenue, orders, error = ask_metabase()
    south = results[METABASE_ROLE][1]
    if abs(float(revenue) - float(south["Revenue (GMV)"])) > 0.001 or orders != south["Orders"] or not error.startswith("permission denied"):
        raise SystemExit(f"Metabase as {METABASE_ROLE} answers revenue {revenue}, orders {orders}, scorecard: {error}")
    regional = [role for role, (group, _) in roles.items() if group == "marts_regional"]
    closed = [relation for relation in relations if relation[0] != "marts" or relation[1] not in {*SPLIT, *SHARED, USERS}]
    lines = [
        "**Rows that each role can read.** The regions add up to the head office, which sees everything.", "",
        *table(["Table", *(f"`{role}`" for role in roles), "Regions added up", "Whole table"], [
            [f"`{t}`", *(f"{results[role][0][t]:,}" for role in roles), f"{sum(results[role][0][t] for role in regional):,}", f"{totals[t]:,}"] for t in SPLIT]),
        "", "**KPIs, as each role gets them.** Every value equals a reference query on the staging views, filtered by hand.", "",
        *table(["KPI", *(f"`{role}`" for role in roles)], [
            [kpi, *(f"{results[role][1][kpi]:,.{decimals}f}" for role in roles)] for kpi, (_, decimals) in KPIS.items()]),
        "", f"**What the regional roles cannot do.** Each of them was refused all of this:", "",
        f"- Read any of the {len(closed)} other tables and views: raw data, staging, intermediate, snapshots, "
        "and the marts that add up all regions.",
        "- Change data, add a region to its own name, switch the policy off, or become the owner.",
        "", f"**Metabase**, connected as `{METABASE_ROLE}`: revenue {float(revenue):,.2f} and {orders:,} orders, the same as above. "
        f"The seller scorecard answers `{error}`.",
    ]
    text = REPORT.read_text(encoding="utf-8")
    text, count = re.subn(r"(<!-- results -->\n).*?(\n<!-- end of results -->)", lambda m: m[1] + "\n".join(lines) + m[2], text, flags=re.DOTALL)
    if count != 1:
        raise SystemExit(f"{REPORT.name} has no place for the results.")
    REPORT.write_text(text, encoding="utf-8")
    print(f"Metabase agrees, through the connection '{name}'. Report: {REPORT.relative_to(Path.cwd())}")


def main():
    parser = argparse.ArgumentParser(description="Check what each regional role can read.")
    parser.add_argument("--report", action="store_true", help="also ask Metabase, and write docs/security.md")
    args = parser.parse_args()
    with connect() as owner:
        roles = {role: (group, regions) for role, group, regions in owner.execute(
            f"select database_role, access_group, array_agg(region) from marts.{USERS} group by 1, 2 order by 2 desc, 1")}
        relations = owner.execute("""select n.nspname, c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
            where c.relkind in ('r', 'v', 'm') and n.nspname not in ('information_schema', 'pg_catalog', 'pg_toast') order by 1, 2""").fetchall()
        problems, results = [], {}
        with ThreadPoolExecutor(4) as pool:
            checked = list(pool.map(lambda item: check_role(item[0], *item[1], relations), roles.items()))
        for role, (found, rows, kpis) in zip(roles, checked):
            problems += found
            results[role] = rows, kpis
        totals = {t: value(owner, f"select count(*) from marts.{t}") for t in SPLIT}
        regional = [role for role, (group, _) in roles.items() if group == "marts_regional"]
        problems += [f"the regions of {t} do not add up" for t in SPLIT if sum(results[role][0][t] for role in regional) != totals[t]]
        for kpi in ("Revenue (GMV)", "Orders", "Revenue at risk"):
            if sum(results[role][1][kpi] or 0 for role in regional) != results["head_office"][1][kpi]:
                problems.append(f"{kpi} of the regions does not add up")
    if problems:
        raise SystemExit("Security problems:\n  " + "\n  ".join(problems))
    print(f"{len(roles)} roles checked on {len(relations)} tables and views: each reads its own rows and nothing else.")
    if args.report:
        write_report(roles, results, totals, relations)


if __name__ == "__main__":
    main()
