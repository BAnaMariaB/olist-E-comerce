"""Split the Olist export into one folder per month, as if each month had been delivered on its own.

Olist is a single export in which nothing ever changes. Here each row goes to the month in which it
would have arrived, and an order comes back in a later month whenever its state has changed:

- orders, items, payments and customers arrive in the month of the purchase;
- a review arrives in the month it was created, or with its order if that comes later;
- products, sellers, category translations and geolocation arrive once, with the first batch;
- the synthetic seller accounts arrive every month, as a full extract of their current state;
- the other synthetic CRM files arrive once, with the last batch.

The assumptions behind these rules are explained in docs/monthly_replay.md.
"""

import csv
import shutil
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

from crm.generate import Order, Sale, account_history, generate, months_between, write_files
from ingestion.sources import CRM_SOURCES, SOURCES, Source

MONTHLY = ("orders", "order_items", "order_payments", "customers", "order_reviews")
REFERENCE = ("products", "sellers", "category_translation", "geolocation")
ACCOUNTS = "crm_accounts"
CRM_ONCE = tuple(table for table in CRM_SOURCES if table != ACCOUNTS)

STATUS_AFTER = {  # Date column -> status of an order for which it is the latest known date.
    "order_delivered_carrier_date": "shipped",
    "order_approved_at": "approved",
}
DATES = ("order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date")


class SplitError(Exception):
    """The export cannot be split as asked."""


class Batch(NamedTuple):
    batch_id: str  # The month it covers up to, such as 2017-01.
    folder: Path
    sources: dict[str, Source]


def next_month(month: str) -> str:
    year, number = map(int, month.split("-"))
    return f"{year + number // 12}-{number % 12 + 1:02}"


def state_at_end_of(month: str, order: dict) -> dict:
    """What was known about an order when the month closed."""
    closing = next_month(month)  # Dates are ISO text, so "2017-01-31 23:59:59" < "2017-02".
    state = dict(order)
    for column in DATES:
        if state[column] >= closing:
            state[column] = ""
    # Olist does not say when an order was canceled. It is assumed to be known from the start.
    if state == order or order["order_status"] in ("canceled", "unavailable") or state["order_delivered_customer_date"]:
        return state
    state["order_status"] = next((status for column, status in STATUS_AFTER.items() if state[column]), "created")
    return state


def order_versions(order: dict, batches: list[str]):
    """Yield (batch, state) for the first batch of an order and for every batch in which it changed."""
    previous = None
    for batch in batches:
        if order["order_purchase_timestamp"] >= next_month(batch):
            continue
        state = state_at_end_of(batch, order)
        if state != previous:
            yield batch, state
        if state == order:
            return
        previous = state
    raise SplitError(f"Order {order['order_id']} still changes after the last batch, {batches[-1]}.")


def read(data_dir: Path, table: str) -> list[dict]:
    with (data_dir / SOURCES[table].file).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def split_tables(tables: dict[str, list[dict]], batches: list[str]) -> dict[str, dict[str, list[dict]]]:
    """Return {batch: {table: rows}} for the five tables that arrive month by month."""
    result = {batch: {table: [] for table in MONTHLY} for batch in batches}

    def batch_of(moment):
        for batch in batches:
            if moment < next_month(batch):
                return batch
        raise SplitError(f"A row dated {moment} arrives after the last batch, {batches[-1]}.")

    first_batch, by_customer = {}, {}
    for order in tables["orders"]:
        for batch, state in order_versions(order, batches):
            first_batch.setdefault(order["order_id"], batch)
            result[batch]["orders"].append(state)
        by_customer[order["customer_id"]] = first_batch[order["order_id"]]
    for table in ("order_items", "order_payments"):
        for row in tables[table]:
            result[first_batch[row["order_id"]]][table].append(row)
    for row in tables["customers"]:
        result[by_customer[row["customer_id"]]]["customers"].append(row)
    for row in tables["order_reviews"]:
        # A few reviews are dated before their order. Nobody can review an order that does not exist yet.
        result[max(batch_of(row["review_creation_date"]), first_batch[row["order_id"]])]["order_reviews"].append(row)
    return result


def crm_input(tables: dict[str, list[dict]]) -> tuple[list[Order], list[Sale]]:
    """The same orders and sales that crm/generate.py reads from the database."""
    def moment(text):
        return datetime.fromisoformat(text) if text else None

    people = {row["customer_id"]: row for row in tables["customers"]}
    latest, sales = {}, {}
    for row in tables["order_reviews"]:
        key = (row["review_creation_date"], row["review_answer_timestamp"])
        # On a full tie the first review_id wins, as in the database query.
        kept = latest.get(row["order_id"])
        if kept is None or key > kept[0] or (key == kept[0] and row["review_id"] < kept[1]):
            latest[row["order_id"]] = (key, row["review_id"], int(row["review_score"]))
    for row in tables["order_items"]:
        key = (row["seller_id"], row["order_id"])
        # In cents, so that adding up is exact.
        sales[key] = sales.get(key, 0) + round(float(row["price"]) * 100) + round(float(row["freight_value"]) * 100)
    orders = [
        Order(row["order_id"], people[row["customer_id"]]["customer_unique_id"], people[row["customer_id"]]["customer_state"],
              row["order_status"], moment(row["order_purchase_timestamp"]), moment(row["order_delivered_customer_date"]),
              moment(row["order_estimated_delivery_date"]), latest[row["order_id"]][2] if row["order_id"] in latest else None,
              moment(row["order_approved_at"]), moment(row["order_delivered_carrier_date"]))
        for row in tables["orders"]]
    return orders, [Sale(seller, order, cents / 100) for (seller, order), cents in sales.items()]


def split(data_dir: Path, out: Path, batches: list[str] | None = None) -> list[Batch]:
    """Write the folders and return the batches in order. By default there is one batch per month."""
    missing = [SOURCES[table].file for table in SOURCES if not (data_dir / SOURCES[table].file).is_file()]
    if missing:
        raise SplitError(f"Missing from {data_dir}:\n  " + "\n  ".join(missing))
    tables = {table: read(data_dir, table) for table in MONTHLY}
    first = min(order["order_purchase_timestamp"] for order in tables["orders"])[:7]
    if not batches:
        last = max(max(order[column] for column in ("order_purchase_timestamp", *DATES)) for order in tables["orders"])
        last = max(last, max(review["review_creation_date"] for review in tables["order_reviews"]))[:7]
        batches = months_between(first, last)
    rows = split_tables(tables, batches)
    crm = crm_input(tables)
    accounts = account_history(*crm, months_between(first, batches[-1]))
    others = generate(*crm)

    if out.exists():
        shutil.rmtree(out)
    result = []
    for batch in batches:
        sources = {table: SOURCES[table] for table in MONTHLY}
        contents = {**rows[batch], ACCOUNTS: accounts[batch]}
        if batch == batches[0]:
            sources |= {table: SOURCES[table] for table in REFERENCE}
        sources[ACCOUNTS] = CRM_SOURCES[ACCOUNTS]
        if batch == batches[-1]:
            sources |= {table: CRM_SOURCES[table] for table in CRM_ONCE}
            contents |= {table: others[table] for table in CRM_ONCE}
        write_files(contents, out / batch, {table: source for table, source in sources.items() if table not in REFERENCE})
        if batch == batches[0]:
            for table in REFERENCE:
                shutil.copy(data_dir / SOURCES[table].file, out / batch)
        result.append(Batch(batch, out / batch, sources))
    return result
