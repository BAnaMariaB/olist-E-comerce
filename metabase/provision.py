"""Build the dashboards in Metabase from metabase/dashboards.py.

Run with: uv run python -m metabase.provision
Running it again updates the same questions and dashboards, so their links keep working.
Changes made by hand to these dashboards in Metabase are overwritten. Anything else is left alone.
"""

import os
import time

from metabase.client import connect
from metabase.dashboards import DASHBOARDS

DATABASE = "Olist warehouse"
COLLECTION = "Olist dashboards"
SCHEMA = "marts"

# Column that links to another mart, and the key it points to. Metabase needs these to filter
# a fact table by a column of a dimension.
LINKS = {
    "fct_orders.purchase_date": "dim_date.date_day",
    "fct_seller_orders.purchase_date": "dim_date.date_day",
    "fct_category_orders.purchase_date": "dim_date.date_day",
    "fct_order_items.purchase_date": "dim_date.date_day",
    "fct_order_items.product_id": "dim_product.product_id",
    "fct_seller_orders.seller_id": "dim_seller.seller_id",
}
KEYS = ["dim_date.date_day", "dim_product.product_id", "dim_seller.seller_id"]

FILTERS = {
    "date": {"id": "f_date", "name": "Purchase date", "slug": "date", "type": "date/all-options"},
    "state": {"id": "f_state", "name": "State", "slug": "state", "type": "string/="},
    "category": {"id": "f_category", "name": "Category", "slug": "category", "type": "string/="},
    "seller_state": {"id": "f_seller_state", "name": "Seller state", "slug": "seller_state", "type": "string/="},
}
# The column each filter acts on, per table. A table that is not listed ignores the filter.
FILTER_COLUMNS = {
    "date": {t: "purchase_date" for t in ("fct_orders", "fct_seller_orders", "fct_category_orders", "fct_order_items")},
    "state": {
        "fct_orders": "delivery_state", "fct_seller_orders": "delivery_state",
        "fct_category_orders": "delivery_state", "fct_order_items": "delivery_state", "dim_customer": "state",
        "fct_support_tickets": "delivery_state",
    },
    "category": {"fct_category_orders": "category", "fct_order_items": "product_id>dim_product.category"},
    "seller_state": {"seller_scorecard": "seller_state", "fct_seller_orders": "seller_id>dim_seller.state"},
}


def warehouse_details():
    # Metabase runs in Docker, so it reaches Postgres by its service name.
    return {
        "host": "postgres", "port": 5432,
        "dbname": os.environ.get("PGDATABASE", "olist"),
        "user": os.environ.get("PGUSER", "olist"),
        "password": os.environ.get("PGPASSWORD", "olist"),
        "schema-filters-type": "inclusion", "schema-filters-patterns": SCHEMA,
        "ssl": False,
    }


def find(items, name):
    return next((item for item in items if item["name"] == name), None)


def connect_warehouse(api):
    body = {"engine": "postgres", "name": DATABASE, "details": warehouse_details()}
    database = find(api.get("database")["data"], DATABASE)
    if database:
        api.put(f"database/{database['id']}", body)
    else:
        database = api.post("database", body)
    return database["id"]


def needed_columns():
    """Every table.column the dashboards use, to know when Metabase has finished reading the marts."""
    needed = set(KEYS) | set(LINKS)
    for dashboard in DASHBOARDS:
        for item in dashboard["cards"]:
            if "table" not in item:
                continue
            columns = [*item["by"], *(column for _, column, _ in item["where"])]
            for measure in item["measures"] or []:
                columns += formula_columns(measure["formula"])
            for column in columns:
                column = column.split(":")[0]
                needed.add(column.split(">")[1] if ">" in column else f"{item['table']}.{column}")
    return needed


def formula_columns(formula):
    if formula[0] == "/":
        return formula_columns(formula[1]) + formula_columns(formula[2])
    return list(formula[1:])


def read_fields(api, database):
    """Ask Metabase to read the marts and return {table.column: field}, waiting until all are there."""
    api.post(f"database/{database}/sync_schema", {})
    needed = needed_columns()
    for _ in range(60):
        tables = [t for t in api.get(f"database/{database}/metadata")["tables"] if t["schema"] == SCHEMA]
        fields = {f"{t['name']}.{f['name']}": f for t in tables for f in t["fields"]}
        missing = sorted(needed - set(fields))
        if not missing:
            return fields, {t["name"]: t["id"] for t in tables}
        time.sleep(2)
    raise SystemExit(f"Metabase cannot find these columns: {', '.join(missing)}. Run `make model` first.")


def link_tables(api, fields):
    for key in KEYS:
        api.put(f"field/{fields[key]['id']}", {"semantic_type": "type/PK"})
    for column, target in LINKS.items():
        api.put(f"field/{fields[column]['id']}", {
            "semantic_type": "type/FK", "fk_target_field_id": fields[target]["id"],
        })


class Builder:
    def __init__(self, database, fields, tables):
        self.database, self.fields, self.tables = database, fields, tables

    def field(self, table, column):
        """`column`, `column:month`, or `link>table.column` for a column of a linked table."""
        options = {}
        if ":" in column:
            column, options["temporal-unit"] = column.split(":")
        if ">" in column:
            link, column = column.split(">")
            options["source-field"] = self.fields[f"{table}.{link}"]["id"]
            found = self.fields[column]
        else:
            found = self.fields[f"{table}.{column}"]
        return ["field", found["id"], {"base-type": found["base_type"], **options}]

    def formula(self, table, formula):
        if formula[0] == "/":
            return ["/", self.formula(table, formula[1]), self.formula(table, formula[2])]
        return [formula[0], *(self.field(table, column) for column in formula[1:])]

    def query(self, item):
        table = item["table"]
        query = {"source-table": self.tables[table]}
        columns = [self.field(table, column) for column in item["by"]]
        if item["measures"]:
            query["aggregation"] = [
                ["aggregation-options", self.formula(table, m["formula"]), {"name": m["name"], "display-name": m["label"]}]
                for m in item["measures"]
            ]
            if columns:
                query["breakout"] = columns
        else:
            query["fields"] = columns
        if item["where"]:
            conditions = [[test, self.field(table, column), value] for test, column, value in item["where"]]
            query["filter"] = conditions[0] if len(conditions) == 1 else ["and", *conditions]
        if item["order"]:
            direction, target = item["order"]
            target = ["aggregation", target] if isinstance(target, int) else self.field(table, target)
            query["order-by"] = [[direction, target]]
        if item["limit"]:
            query["limit"] = item["limit"]
        return {"database": self.database, "type": "query", "query": query}

    def settings(self, item):
        settings = dict(item["settings"])
        styles = settings.pop("styles", {})
        columns = {name: dict(style) for name, style in styles.items()}
        for m in item["measures"] or []:
            columns[m["name"]] = {**m["style"], "column_title": m["label"]}
        for name, label in item["labels"].items():
            columns.setdefault(name, {})["column_title"] = label  # wins over the measure's own label
        settings["column_settings"] = {f'["name","{name}"]': style for name, style in columns.items()}
        if item["display"] == "scalar":
            settings["scalar.field"] = item["measures"][0]["name"]
        elif item["measures"] and item["display"] != "table":
            settings["graph.dimensions"] = [c.split(":")[0].split(".")[-1] for c in item["by"]]
            settings["graph.metrics"] = [m["name"] for m in item["measures"]]
            settings["series_settings"] = {
                m["name"]: {"color": item["colors"].get(m["name"]), "title": m["label"]} for m in item["measures"]
            }
        return settings


def save(api, kind, existing, body):
    """Update the item that has this name, or create it."""
    found = find(existing, body["name"])
    if found:
        return api.put(f"{kind}/{found['id']}", body)
    return api.post(kind, body)


def parameter_mappings(builder, dashboard, item, card_id):
    mappings = []
    for name in dashboard["filters"]:
        column = FILTER_COLUMNS[name].get(item["table"])
        if column and name not in item["ignores"]:
            mappings.append({
                "parameter_id": FILTERS[name]["id"], "card_id": card_id,
                "target": ["dimension", builder.field(item["table"], column), {"stage-number": 0}],
            })
    return mappings


def text_box(item):
    kind = "heading" if "heading" in item else "text"
    return {
        "card_id": None, "parameter_mappings": [],
        "visualization_settings": {
            "virtual_card": {"name": None, "display": kind, "visualization_settings": {}, "dataset_query": {}, "archived": False},
            "text": item[kind], "dashcard.background": False,
        },
    }


def build(api):
    database = connect_warehouse(api)
    fields, tables = read_fields(api, database)
    link_tables(api, fields)
    builder = Builder(database, fields, tables)

    collection = find(api.get("collection"), COLLECTION) or api.post("collection", {"name": COLLECTION})
    contents = f"collection/{collection['id']}/items?limit=500&models="
    cards = api.get(contents + "card")["data"]
    dashboards = api.get(contents + "dashboard")["data"]

    links = []
    for dashboard in DASHBOARDS:
        layout, column, row, row_height = [], 0, 0, 0
        for number, item in enumerate(dashboard["cards"], start=1):
            width, height = item["size"]
            if column + width > 24:
                column, row, row_height = 0, row + row_height, 0
            if "table" in item:
                saved = save(api, "card", cards, {
                    "name": item["name"], "description": item["about"], "display": item["display"], "type": "question",
                    "collection_id": collection["id"], "dataset_query": builder.query(item),
                    "visualization_settings": builder.settings(item),
                })
                content = {
                    "card_id": saved["id"], "visualization_settings": {"card.title": item["title"]},
                    "parameter_mappings": parameter_mappings(builder, dashboard, item, saved["id"]),
                }
            else:
                content = text_box(item)
            # A negative id tells Metabase that this is a new box on the dashboard.
            layout.append({"id": -number, "row": row, "col": column, "size_x": width, "size_y": height, "series": [], **content})
            column, row_height = column + width, max(row_height, height)

        page = save(api, "dashboard", dashboards, {
            "name": dashboard["name"], "description": dashboard["about"], "collection_id": collection["id"],
        })
        api.put(f"dashboard/{page['id']}", {
            "parameters": [FILTERS[name] for name in dashboard["filters"]],
            "dashcards": layout, "width": "full",
        })
        links.append((dashboard["name"], f"{api.url}/dashboard/{page['id']}"))
    return links


def main():
    api = connect()
    print("Dashboards ready:")
    for name, link in build(api):
        print(f"  {name}: {link}")


if __name__ == "__main__":
    main()
