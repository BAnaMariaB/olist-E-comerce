"""Check the dashboards against the database. Writes docs/dashboard_check.md and docs/kpi_reconciliation.md.

Run with: uv run python -m metabase.check
1. Every chart must return rows.
2. Every KPI tile must equal a reference query. The references read the staging views and repeat
   the KPI rules on purpose, so a mistake in the marts or in Metabase shows up as a difference.
3. The filters must reach the tiles: the same KPIs are compared for one state and for one year.
4. The Power BI values recorded in docs/powerbi_check.md must agree too.
"""

import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg

from metabase.client import connect
from metabase.provision import COLLECTION, FILTERS, find

DOCS = Path(__file__).resolve().parent.parent / "docs"
REPORT, POWER_BI, RECONCILIATION = DOCS / "dashboard_check.md", DOCS / "powerbi_check.md", DOCS / "kpi_reconciliation.md"
TEST_STATE = "RJ"

COUNTED = "o.order_status in ('delivered', 'shipped', 'invoiced', 'processing', 'approved')"
DATED = "o.order_status = 'delivered' and o.delivered_at is not null and o.estimated_delivery_at is not null"
LATE = f"{DATED} and o.delivered_at::date > o.estimated_delivery_at::date"
ORDERS = "staging.stg_orders o join staging.stg_customers c using (customer_id)"
ITEMS = f"staging.stg_order_items i join {ORDERS.replace('staging.stg_orders o', 'staging.stg_orders o using (order_id)')}"
REVIEWS = """(select distinct on (order_id) order_id, review_score from staging.stg_order_reviews
              order by order_id, review_created_at desc, review_answered_at desc, review_id) r"""
BAD = f"{COUNTED} and (({LATE}) or r.review_score <= 2)"

# Tile name: reference query. {state} becomes a condition on the delivery state.
REFERENCES = {
    "Revenue (GMV)": f"select sum(i.price + i.freight_value) from {ITEMS} where {COUNTED} {{state}}",
    "Orders": f"select count(*) from {ORDERS} where {COUNTED} {{state}}",
    "Average order value": f"""select (select sum(i.price + i.freight_value) from {ITEMS} where {COUNTED} {{state}})
                                      / (select count(*) from {ORDERS} where {COUNTED} {{state}})""",
    "Late-delivery rate": f"select avg(case when {LATE} then 1.0 else 0 end) from {ORDERS} where {DATED} {{state}}",
    "Late orders": f"select count(*) from {ORDERS} where {LATE} {{state}}",
    "Delivery time (days)": f"""select avg(extract(epoch from o.delivered_at - o.purchased_at) / 86400)
                                from {ORDERS} where o.order_status = 'delivered' {{state}}""",
    "Average review score": f"select avg(r.review_score) from {ORDERS} join {REVIEWS} using (order_id) where true {{state}}",
    "Cancellation rate": f"""select avg(case when o.order_status in ('canceled', 'unavailable') then 1.0 else 0 end)
                             from {ORDERS} where true {{state}}""",
    "Freight ratio": f"select avg(i.freight_value / i.price) from {ITEMS} where true {{state}}",
    "Revenue at risk": f"""select sum(i.price + i.freight_value) from {ITEMS} left join {REVIEWS} using (order_id)
                           where {BAD} {{state}}""",
    "Repeat-purchase rate": f"""select avg(case when orders >= 2 then 1.0 else 0 end) from (
                                    select c.customer_unique_id, count(*) as orders from {ORDERS}
                                    where {COUNTED} group by 1) people""",
}
# The CRM page. Its data is synthetic, but the arithmetic is checked in the same way.
SYNTHETIC = " (synthetic data)"
TICKETS = f"staging.stg_crm_support_tickets t join {ORDERS.replace('staging.stg_orders o', 'staging.stg_orders o using (order_id)')}"
REFERENCES |= {
    "At-risk customers" + SYNTHETIC: f"""
        select count(*) from (
            select c.customer_unique_id, max(o.purchased_at) filter (where {COUNTED})::date as last_day,
                   bool_or(r.review_score <= 2) as is_unhappy,
                   bool_or(o.order_id in (select order_id from staging.stg_crm_support_tickets where closed_at is null)) as has_open_ticket
            from {ORDERS} left join {REVIEWS} using (order_id) group by 1) people
        where last_day <= (select max(o.purchased_at)::date from staging.stg_orders o where {COUNTED}) - 180
          and (is_unhappy or has_open_ticket)""",
    "Campaign conversion rate" + SYNTHETIC: "select avg(is_converted) from staging.stg_crm_campaign_touches",
    "SLA breach rate" + SYNTHETIC: f"""
        select avg(case when extract(epoch from t.closed_at - t.opened_at) / 3600 > t.sla_hours then 1.0 else 0 end)
        from {TICKETS} where t.closed_at is not null {{state}}""",
    "Win rate" + SYNTHETIC: """select sum((stage = 'won')::integer)::numeric / sum((stage in ('won', 'lost'))::integer)
                               from staging.stg_crm_opportunities""",
}
# A customer's state is the one of the latest order.
REPEAT_IN_STATE = f"""
    select avg(case when people.orders >= 2 then 1.0 else 0 end) from (
        select c.customer_unique_id, count(*) filter (where {COUNTED}) as orders,
               (array_agg(c.state order by o.purchased_at desc, o.order_id))[1] as state
        from {ORDERS} group by 1) people
    where people.orders > 0 and people.state = '{TEST_STATE}'"""

# Scope: (condition for the reference query, dashboard filters).
SCOPES = {
    "No filter": ("", {}),
    "State RJ": (f"and c.state = '{TEST_STATE}'", {"state": [TEST_STATE]}),
    "Year 2018": ("and extract(year from o.purchased_at) = 2018", {"date": "2018-01-01~2018-12-31"}),
}
# Campaigns and deals have no state, at-risk customers have no simple reference by state,
# and the CRM page has no date filter.
SYNTHETIC_NAMES = {name for name in REFERENCES if name.endswith(SYNTHETIC)}
LEFT_OUT = {"No filter": set(), "State RJ": SYNTHETIC_NAMES - {"SLA breach rate" + SYNTHETIC}, "Year 2018": SYNTHETIC_NAMES}


def reference(name, scope):
    if (name, scope) == ("Repeat-purchase rate", "State RJ"):
        return REPEAT_IN_STATE
    return REFERENCES[name].format(state=SCOPES[scope][0])


def run_card(api, dashboard, box, filters):
    # Always sent, even when empty: Metabase remembers the last value and would show it on the dashboard.
    parameters = [
        {"id": filter_["id"], "type": filter_["type"], "value": filters.get(name), "target": mapping["target"]}
        for name, filter_ in FILTERS.items() for mapping in box["parameter_mappings"] if mapping["parameter_id"] == filter_["id"]
    ]
    path = f"dashboard/{dashboard['id']}/dashcard/{box['id']}/card/{box['card_id']}/query"
    result = api.post(path, {"parameters": parameters})
    if result.get("error") or result["status"] != "completed":
        raise SystemExit(f"{box['card']['name']} failed: {result.get('error')}")
    return result["data"]["rows"]


def write_reconciliation(values):
    """Put the three-way table in docs/kpi_reconciliation.md. Returns the KPIs that differ."""
    lines, wrong = [], []
    for line in POWER_BI.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 5 or cells[1] not in SCOPES:
            continue
        name, scope, _, power_bi, _ = cells
        decimals = len(power_bi.partition(".")[2])
        expected, metabase = values[name, scope]
        shown = [f"{expected:,.{decimals}f}", f"{metabase:,.{decimals}f}", power_bi]
        same = len(set(shown)) == 1
        lines.append(f"| {name} | {scope} | {' | '.join(shown)} | {'none' if same else '**yes**'} |")
        if not same:
            wrong.append(f"{name} ({scope}) in the three-way table")
    if not lines:
        raise SystemExit(f"No Power BI value found in {POWER_BI.name}")
    table = "\n".join(["| KPI | Filter | Reference SQL | Metabase | Power BI | Difference |", "|---|---|---|---|---|---|", *lines])
    text = RECONCILIATION.read_text(encoding="utf-8")
    text = re.sub(r"(<!-- table -->\n).*?(\n<!-- end of table -->)", lambda m: m[1] + table + m[2], text, flags=re.DOTALL)
    RECONCILIATION.write_text(text, encoding="utf-8")
    return wrong


def main():
    api = connect()
    collection = find(api.get("collection"), COLLECTION)
    pages = [api.get(f"dashboard/{d['id']}") for d in api.get(f"collection/{collection['id']}/items?models=dashboard")["data"]]
    boxes = [(page, box) for page in pages for box in page["dashcards"] if box["card_id"]]
    tiles = {box["card"]["name"]: (page, box) for page, box in boxes}

    asked = [(name, scope) for scope in SCOPES for name in REFERENCES if name not in LEFT_OUT[scope]]
    filtered = [(name, scope) for name, scope in asked if scope != "No filter"]
    with ThreadPoolExecutor(4) as pool:
        found = dict(zip(filtered, pool.map(lambda pair: run_card(api, *tiles[pair[0]], SCOPES[pair[1]][1])[0][0], filtered)))
        # Without a filter last, so that the dashboards open unfiltered afterwards.
        rows = dict(zip((box["card"]["name"] for _, box in boxes), pool.map(lambda pair: run_card(api, *pair, {}), boxes)))
    empty = [name for name, returned in rows.items() if not returned]
    found |= {(name, "No filter"): rows[name][0][0] for name in REFERENCES}

    lines, wrong, values = [], list(empty), {}
    with psycopg.connect(
        host=os.environ.get("PGHOST", "127.0.0.1"), port=os.environ.get("PGPORT", "5432"), user=os.environ.get("PGUSER", "olist"),
        password=os.environ.get("PGPASSWORD", "olist"), dbname=os.environ.get("PGDATABASE", "olist"),
    ) as connection:
        for name, scope in asked:
            expected, value = float(connection.execute(reference(name, scope)).fetchone()[0]), float(found[name, scope])
            values[name, scope] = expected, value
            # Delivery days are stored with two decimals, so their average may differ slightly.
            same = abs(value - expected) < (0.001 if "days" in name else 0.000001)
            lines.append(f"| {name} | {scope} | {expected:,.4f} | {value:,.4f} | {'yes' if same else '**no**'} |")
            if not same:
                wrong.append(f"{name} ({scope})")
    wrong += write_reconciliation(values)

    REPORT.write_text("\n".join([
        "# Dashboard check", "",
        "Written by `make check-dashboards`. The reference queries read the staging views, not the marts, "
        "and are listed in `metabase/check.py`. [kpi_reconciliation.md](kpi_reconciliation.md) adds Power BI.", "",
        f"- Charts and tiles that return data: {len(boxes) - len(empty)} of {len(boxes)}",
        f"- KPI values that match the reference: {sum('| yes |' in line for line in lines)} of {len(lines)}", "",
        "| KPI | Filter | Reference SQL | Metabase | Same |", "|---|---|---|---|---|", *lines, "",
    ]))
    print(f"{len(boxes)} charts and {len(lines)} KPI values checked. Report: {REPORT.relative_to(Path.cwd())}")
    if wrong:
        raise SystemExit("Problems: " + ", ".join(wrong))


if __name__ == "__main__":
    main()
