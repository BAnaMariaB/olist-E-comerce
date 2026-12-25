"""Export what the Power BI page needs, because Power BI on Windows cannot reach Postgres on the Mac.

Run with: uv run --with pyarrow python -m powerbi.export
Writes five Parquet files and check.dax to data/powerbi/ (not stored in git).
Connection settings come from the standard PG* environment variables.

The export only picks columns and changes no value. Parquet rather than CSV: it stores the column
types, so Power BI cannot misread dates or decimals on a computer with French settings.
"""

import os
from pathlib import Path

import psycopg
import pyarrow as pa
import pyarrow.parquet as pq

from metabase.check import REFERENCES

OUTPUT = Path(__file__).resolve().parent.parent / "data" / "powerbi"

TEXT, DATE, WHOLE, MONEY = pa.string(), pa.date32(), pa.int64(), pa.decimal128(14, 2)

# Only the columns the page uses. fct_seller_orders has no order_id on purpose: Power BI would offer to
# join it to fct_orders, and dates and states would then reach it by two routes.
TABLES = {
    "fct_orders": ("marts.fct_orders", {
        "order_id": TEXT, "purchase_date": DATE, "delivery_state": TEXT, "is_revenue_status": WHOLE, "is_canceled": WHOLE,
        "is_delivered_with_dates": WHOLE, "is_late": WHOLE, "review_score": WHOLE, "revenue": MONEY}),
    "fct_seller_orders": ("marts.fct_seller_orders", {
        "purchase_date": DATE, "delivery_state": TEXT, "revenue_at_risk": MONEY}),
    "dim_customer": ("marts.dim_customer", {
        "customer_unique_id": TEXT, "state": TEXT, "rfm_segment": TEXT, "has_purchased": WHOLE, "is_repeat": WHOLE, "revenue": MONEY}),
    "dim_date": ("marts.dim_date", {
        "date_day": DATE, "year": WHOLE, "month": WHOLE, "month_start": DATE, "is_trend_period": WHOLE}),
    # The marts have no table with one row per state, which the state slicer needs.
    "dim_state": ("(select distinct state from marts.dim_geography) states", {"state": TEXT}),
}

# The measures in measures.tmdl that have a reference query in metabase/check.py.
CHECKED = ["Revenue (GMV)", "Orders", "Average order value", "Revenue at risk", "Average review score",
           "Late-delivery rate", "Cancellation rate", "Repeat-purchase rate"]

# The customer's state is the one of the latest order.
REPEAT_IN_STATE = """
    select avg(case when people.orders >= 2 then 1.0 else 0 end) from (
        select c.customer_unique_id,
               count(*) filter (where o.order_status in ('delivered', 'shipped', 'invoiced', 'processing', 'approved')) as orders,
               (array_agg(c.state order by o.purchased_at desc, o.order_id))[1] as state
        from staging.stg_orders o join staging.stg_customers c using (customer_id) group by 1) people
    where people.orders > 0 and people.state = 'RJ'"""

# Label: (condition for the reference query, the same filter in DAX).
SCOPES = {
    "No filter": ("", None),
    "State RJ": ("and c.state = 'RJ'", 'dim_state[state] = "RJ"'),
    "Year 2018": ("and extract(year from o.purchased_at) = 2018", "dim_date[year] = 2018"),
}


def export_tables(connection):
    for name, (source, columns) in TABLES.items():
        rows = connection.execute(f"select {', '.join(columns)} from {source} order by 1, 2" if len(columns) > 1
                                  else f"select {', '.join(columns)} from {source} order by 1").fetchall()
        schema = pa.schema(list(columns.items()))
        table = pa.table({field.name: pa.array(values, field.type) for field, values in zip(schema, zip(*rows))}, schema=schema)
        pq.write_table(table, OUTPUT / f"{name}.parquet", compression="snappy")
        print(f"{name:<20}{table.num_rows:>9,} rows")


def write_check(connection):
    """A DAX query that puts every KPI next to the value from the staging views."""
    rows = []
    for scope, (condition, dax_filter) in SCOPES.items():
        for name in CHECKED:
            query = REPEAT_IN_STATE if (name, scope) == ("Repeat-purchase rate", "State RJ") else REFERENCES[name].format(state=condition)
            expected = float(connection.execute(query).fetchone()[0])
            value = f"CALCULATE ( [{name}], {dax_filter} )" if dax_filter else f"[{name}]"
            rows.append(f'        ROW ( "KPI", "{name}", "Filter", "{scope}", "Reference SQL", {expected!r}, "Power BI", {value} )')
    (OUTPUT / "check.dax").write_text("\n".join([
        "// Written by powerbi/export.py. Run it in DAX query view: every line must say yes.",
        "// Only used for checking, not for the report.",
        "EVALUATE",
        "ADDCOLUMNS (",
        "    UNION (", ",\n".join(rows), "    ),",
        '    "Same", IF ( ABS ( [Reference SQL] - [Power BI] ) < 0.000001, "yes", "NO" )',
        ")", "",
    ]), encoding="utf-8")
    print(f"check.dax           {len(rows):>9,} values to compare")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with psycopg.connect(
        host=os.environ.get("PGHOST", "127.0.0.1"), port=os.environ.get("PGPORT", "5432"), user=os.environ.get("PGUSER", "olist"),
        password=os.environ.get("PGPASSWORD", "olist"), dbname=os.environ.get("PGDATABASE", "olist"),
    ) as connection:
        export_tables(connection)
        write_check(connection)


if __name__ == "__main__":
    main()
