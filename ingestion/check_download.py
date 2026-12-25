"""Compare the loaded data with the project brief and write the evidence.

Covers what brief section 3 asks to verify (row counts, status values, orders
with several reviews), plus the keys and links the data model relies on.
The loader has already checked the column names.

Usage: python -m ingestion.check_download [--out docs/download_check.md]
"""

import argparse
import sys
from pathlib import Path

import psycopg
from psycopg import sql

from ingestion.load_raw import DEFAULT_BATCH, LoadError
from ingestion.sources import SOURCES

# One batch only, so the check stays right once the monthly replay adds more.
QUERIES = [
    ("Order status values",
     "Revenue keeps delivered, shipped, invoiced, processing and approved. "
     "Any status not named in brief section 1.3 needs a decision.",
     """SELECT order_status, count(*) AS orders,
               round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS pct
        FROM orders GROUP BY 1 ORDER BY 2 DESC"""),
    ("Orders per month",
     "Shows which first and last months are too sparse for trend charts.",
     """SELECT left(order_purchase_timestamp, 7) AS month, count(*) AS orders
        FROM orders GROUP BY 1 ORDER BY 1"""),
    ("Reviews per order",
     "More than one review means staging must keep the latest.",
     """SELECT reviews, count(*) AS orders FROM (
            SELECT count(r.order_id) AS reviews
            FROM orders o LEFT JOIN order_reviews r USING (order_id)
            GROUP BY o.order_id) x
        GROUP BY 1 ORDER BY 1"""),
    ("Reviews tied for latest",
     "Orders whose latest review_creation_date is shared by several reviews. "
     "If above zero, quirk 9 needs a tie-breaker.",
     """SELECT count(*) AS orders FROM (
            SELECT order_id FROM (
                SELECT order_id, rank() OVER (
                    PARTITION BY order_id ORDER BY review_creation_date DESC) AS rk
                FROM order_reviews) ranked
            WHERE rk = 1 GROUP BY order_id HAVING count(*) > 1) tied"""),
    ("Is each key unique?",
     "`extra_rows` above zero means the column is not a primary key.",
     """SELECT 'orders.order_id' AS key, count(*) - count(DISTINCT order_id) AS extra_rows FROM orders
        UNION ALL SELECT 'customers.customer_id', count(*) - count(DISTINCT customer_id) FROM customers
        UNION ALL SELECT 'sellers.seller_id', count(*) - count(DISTINCT seller_id) FROM sellers
        UNION ALL SELECT 'products.product_id', count(*) - count(DISTINCT product_id) FROM products
        UNION ALL SELECT 'order_reviews.review_id', count(*) - count(DISTINCT review_id) FROM order_reviews
        UNION ALL SELECT 'order_reviews (review_id, order_id)', count(*) - count(DISTINCT (review_id, order_id)) FROM order_reviews
        UNION ALL SELECT 'order_items (order_id, order_item_id)', count(*) - count(DISTINCT (order_id, order_item_id)) FROM order_items
        UNION ALL SELECT 'order_payments (order_id, payment_sequential)', count(*) - count(DISTINCT (order_id, payment_sequential)) FROM order_payments
        UNION ALL SELECT 'category_translation.product_category_name', count(*) - count(DISTINCT product_category_name) FROM category_translation
        UNION ALL SELECT 'geolocation.zip_code_prefix', count(*) - count(DISTINCT geolocation_zip_code_prefix) FROM geolocation
        ORDER BY 1"""),
    ("Rows without a match",
     "Links that will fail a relationships test, or gaps to label in staging.",
     """SELECT 'orders without items' AS gap, count(*) AS rows FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.order_id = o.order_id)
        UNION ALL SELECT 'orders without payment', count(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_payments p WHERE p.order_id = o.order_id)
        UNION ALL SELECT 'orders without customer', count(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM customers c WHERE c.customer_id = o.customer_id)
        UNION ALL SELECT 'items without order', count(*) FROM order_items i WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.order_id = i.order_id)
        UNION ALL SELECT 'items without product', count(*) FROM order_items i WHERE NOT EXISTS (SELECT 1 FROM products p WHERE p.product_id = i.product_id)
        UNION ALL SELECT 'items without seller', count(*) FROM order_items i WHERE NOT EXISTS (SELECT 1 FROM sellers s WHERE s.seller_id = i.seller_id)
        UNION ALL SELECT 'products without category', count(*) FROM products WHERE product_category_name IS NULL
        UNION ALL SELECT 'products with untranslated category', count(*) FROM products p WHERE product_category_name IS NOT NULL AND NOT EXISTS (SELECT 1 FROM category_translation t WHERE t.product_category_name = p.product_category_name)
        UNION ALL SELECT 'customers with zip not in geolocation', count(*) FROM customers c WHERE NOT EXISTS (SELECT 1 FROM geolocation g WHERE g.geolocation_zip_code_prefix = c.customer_zip_code_prefix)
        UNION ALL SELECT 'sellers with zip not in geolocation', count(*) FROM sellers s WHERE NOT EXISTS (SELECT 1 FROM geolocation g WHERE g.geolocation_zip_code_prefix = s.seller_zip_code_prefix)
        ORDER BY 1"""),
    ("Delivery dates by status",
     "Delivered orders with a missing date are left out of the late-delivery rate.",
     """SELECT order_status, count(*) AS orders,
               count(order_delivered_carrier_date) AS with_carrier_date,
               count(order_delivered_customer_date) AS with_delivery_date
        FROM orders GROUP BY 1 ORDER BY 2 DESC"""),
    ("Repeat customers",
     "Base size for the repeat-purchase rate, all statuses.",
     """SELECT count(*) AS customers, count(*) FILTER (WHERE n > 1) AS with_2_or_more_orders
        FROM (SELECT c.customer_unique_id, count(*) AS n
              FROM orders JOIN customers c USING (customer_id) GROUP BY 1) x"""),
    ("Raw revenue to reconcile against",
     "The marts must match this to the cent (brief section 1.6).",
     """SELECT sum(price::numeric + freight_value::numeric) AS revenue_brl,
               count(DISTINCT order_id) AS orders, count(*) AS items
        FROM order_items JOIN orders USING (order_id)
        WHERE order_status IN ('delivered', 'shipped', 'invoiced', 'processing', 'approved')"""),
]


def markdown_table(cursor) -> str:
    names = [column.name for column in cursor.description]
    rows = [names, ["---"] * len(names), *cursor.fetchall()]
    return "\n".join(
        "| " + " | ".join("" if v is None else str(v) for v in row) + " |" for row in rows)


def build_report(conn, batch_id: str) -> str:
    # Temporary views limit every query below to the chosen batch.
    for table in SOURCES:
        conn.execute(sql.SQL(
            "CREATE OR REPLACE TEMP VIEW {} AS SELECT * FROM {} WHERE _batch_id = {}"
        ).format(sql.Identifier(table), sql.Identifier("raw", table), sql.Literal(batch_id)))

    if conn.execute("SELECT count(*) FROM orders").fetchone()[0] == 0:
        raise LoadError(f"Batch '{batch_id}' is not loaded. Run `make load` first.")

    counts = " UNION ALL ".join(
        f"SELECT '{table}' AS table, count(*) AS rows FROM {table}" for table in SOURCES
    ) + " ORDER BY 1"
    parts = [
        "# Download check", "",
        f"Generated by `make check` from batch `{batch_id}`. Do not edit by hand.",
        "", "## Rows per file", "", markdown_table(conn.execute(counts)),
    ]
    for title, note, query in QUERIES:
        parts += ["", f"## {title}", "", note, "", markdown_table(conn.execute(query))]
    return "\n".join(parts) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the loaded data against the brief.")
    parser.add_argument("--batch-id", default=DEFAULT_BATCH)
    parser.add_argument("--out", type=Path, default=Path("docs/download_check.md"))
    args = parser.parse_args()
    try:
        with psycopg.connect(client_encoding="utf8") as conn:
            report = build_report(conn, args.batch_id)
    except psycopg.errors.UndefinedTable:
        print("Nothing is loaded yet. Run `make load` first.", file=sys.stderr)
        return 1
    except LoadError as error:
        print(error, file=sys.stderr)
        return 1
    args.out.write_text(report, encoding="utf-8")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
