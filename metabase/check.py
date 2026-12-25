"""Check the dashboards against the database and write docs/dashboard_check.md.

Run with: uv run python -m metabase.check
1. Every chart must return rows.
2. Every KPI tile must equal a reference query. The references read the staging views and repeat
   the KPI rules on purpose, so a mistake in the marts or in Metabase shows up as a difference.
3. The state filter must reach the tiles: the same KPIs are compared for one state.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg

from metabase.client import connect
from metabase.provision import COLLECTION, FILTERS, find

REPORT = Path(__file__).resolve().parent.parent / "docs" / "dashboard_check.md"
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
# A customer's state is the one of the latest order, so these have no simple reference by state.
# Campaigns and deals have no state.
NOT_BY_STATE = {"Repeat-purchase rate", *(name + SYNTHETIC for name in ("At-risk customers", "Campaign conversion rate", "Win rate"))}


def run_card(api, dashboard, box, state=None):
    # Always sent, even when empty: Metabase remembers the last value and would show it on the dashboard.
    parameters = [
        {"id": m["parameter_id"], "type": FILTERS["state"]["type"], "value": [state] if state else None, "target": m["target"]}
        for m in box["parameter_mappings"] if m["parameter_id"] == FILTERS["state"]["id"]
    ]
    path = f"dashboard/{dashboard['id']}/dashcard/{box['id']}/card/{box['card_id']}/query"
    result = api.post(path, {"parameters": parameters})
    if result.get("error") or result["status"] != "completed":
        raise SystemExit(f"{box['card']['name']} failed: {result.get('error')}")
    return result["data"]["rows"]


def main():
    api = connect()
    collection = find(api.get("collection"), COLLECTION)
    pages = [api.get(f"dashboard/{d['id']}") for d in api.get(f"collection/{collection['id']}/items?models=dashboard")["data"]]
    boxes = [(page, box) for page in pages for box in page["dashcards"] if box["card_id"]]
    tiles = {box["card"]["name"]: (page, box) for page, box in boxes}

    with ThreadPoolExecutor(4) as pool:
        by_state = [name for name in REFERENCES if name not in NOT_BY_STATE]
        one_state = dict(zip(by_state, pool.map(lambda name: run_card(api, *tiles[name], TEST_STATE)[0][0], by_state)))
        # Without a filter last, so that the dashboards open unfiltered afterwards.
        rows = dict(zip((box["card"]["name"] for _, box in boxes), pool.map(lambda pair: run_card(api, *pair), boxes)))
    empty = [name for name, found in rows.items() if not found]
    everything = {name: rows[name][0][0] for name in REFERENCES}

    lines, wrong = [], list(empty)
    with psycopg.connect(
        host=os.environ.get("PGHOST", "127.0.0.1"), port=os.environ.get("PGPORT", "5432"), user=os.environ.get("PGUSER", "olist"),
        password=os.environ.get("PGPASSWORD", "olist"), dbname=os.environ.get("PGDATABASE", "olist"),
    ) as connection:
        for scope, shown, condition in (("All of Brazil", everything, ""), (TEST_STATE, one_state, f"and c.state = '{TEST_STATE}'")):
            for name, value in shown.items():
                expected = float(connection.execute(REFERENCES[name].format(state=condition)).fetchone()[0])
                # Delivery days are stored with two decimals, so their average may differ slightly.
                same = abs(float(value) - expected) < (0.001 if "days" in name else 0.000001)
                lines.append(f"| {name} | {scope} | {expected:,.4f} | {float(value):,.4f} | {'yes' if same else '**no**'} |")
                if not same:
                    wrong.append(f"{name} ({scope})")

    REPORT.write_text("\n".join([
        "# Dashboard check", "",
        "Written by `make check-dashboards`. The reference queries read the staging views, not the marts, "
        "and are listed in `metabase/check.py`.", "",
        f"- Charts and tiles that return data: {len(boxes) - len(empty)} of {len(boxes)}",
        f"- KPI values that match the reference: {sum('| yes |' in line for line in lines)} of {len(lines)}", "",
        "| KPI | Filter | Reference SQL | Metabase | Same |", "|---|---|---|---|---|", *lines, "",
    ]))
    print(f"{len(boxes)} charts and {len(lines)} KPI values checked. Report: {REPORT.relative_to(Path.cwd())}")
    if wrong:
        raise SystemExit("Problems: " + ", ".join(wrong))


if __name__ == "__main__":
    main()
