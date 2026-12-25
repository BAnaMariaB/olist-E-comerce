"""Tests of the monthly split and of the account history, on made-up orders. No database needed."""

from collections import Counter

import pytest

from crm.generate import account_history, generate, months_between
from replay.split import DATES, SplitError, crm_input, order_versions, read, split_tables
from tests.make_fixture import write

MONTHS = months_between("2017-01", "2018-12")


def order(status, approved="", carrier="", delivered=""):
    return {"order_id": "o1", "customer_id": "c1", "order_status": status, "order_purchase_timestamp": "2017-01-30 10:00:00",
            "order_approved_at": approved, "order_delivered_carrier_date": carrier, "order_delivered_customer_date": delivered,
            "order_estimated_delivery_date": "2017-03-20 00:00:00"}


JAN, FEB, MAR = "2017-01-31 23:59:59", "2017-02-01 00:00:00", "2017-03-05 12:00:00"


@pytest.mark.parametrize("final, expected", [
    (order("delivered", JAN, FEB, MAR), [("2017-01", "approved"), ("2017-02", "shipped"), ("2017-03", "delivered")]),
    (order("delivered", FEB, MAR, MAR), [("2017-01", "created"), ("2017-02", "approved"), ("2017-03", "delivered")]),
    (order("delivered", JAN, JAN, JAN), [("2017-01", "delivered")]),
    (order("shipped", JAN, FEB), [("2017-01", "approved"), ("2017-02", "shipped")]),
    # Shipped before its approval was recorded: the parcel is what is known in January.
    (order("shipped", FEB, JAN), [("2017-01", "shipped"), ("2017-02", "shipped")]),
    # No date tells when these two statuses began, so they start with the approval.
    (order("invoiced", FEB), [("2017-01", "created"), ("2017-02", "invoiced")]),
    # Canceled from the start, but its later dates still arrive in their own month.
    (order("canceled", JAN, FEB), [("2017-01", "canceled"), ("2017-02", "canceled")]),
    (order("created"), [("2017-01", "created")]),
])
def test_an_order_comes_back_each_month_it_changes(final, expected):
    versions = list(order_versions(final, MONTHS))
    assert [(batch, state["order_status"]) for batch, state in versions] == expected
    assert versions[-1][1] == final


def test_an_order_that_changes_after_the_last_batch_is_refused():
    with pytest.raises(SplitError, match="still changes"):
        list(order_versions(order("delivered", JAN, FEB, MAR), ["2017-01", "2017-02"]))


@pytest.fixture(scope="module")
def tables(tmp_path_factory):
    folder = tmp_path_factory.mktemp("export")
    write(folder)
    return {table: read(folder, table) for table in ("orders", "order_items", "order_payments", "customers", "order_reviews")}


@pytest.fixture(scope="module")
def batches(tables):
    return split_tables(tables, MONTHS)


def test_every_row_arrives_once_and_orders_end_as_in_the_export(tables, batches):
    for table in ("order_items", "order_payments", "customers", "order_reviews"):
        arrived = Counter(tuple(row.values()) for rows in batches.values() for row in rows[table])
        assert arrived == Counter(tuple(row.values()) for row in tables[table])
    final = {row["order_id"]: row for rows in batches.values() for row in rows["orders"]}
    assert final == {row["order_id"]: row for row in tables["orders"]}


def test_nothing_arrives_before_it_happened_or_before_its_order(batches):
    known = set()
    for month, rows in batches.items():
        assert all(row[column][:7] <= month for row in rows["orders"] for column in DATES)
        assert all(row["review_creation_date"][:7] <= month for row in rows["order_reviews"])
        known |= {row["order_id"] for row in rows["orders"]}
        assert {row["order_id"] for table in ("order_items", "order_payments", "order_reviews") for row in rows[table]} <= known


def test_a_review_dated_before_its_order_waits_for_it(tables):
    early = {**tables["order_reviews"][-1], "review_creation_date": "2017-01-05 00:00:00"}
    batches = split_tables({**tables, "order_reviews": [early]}, MONTHS)
    arrived = [month for month, rows in batches.items() if rows["order_reviews"]]
    ordered = [month for month, rows in batches.items() if early["order_id"] in {row["order_id"] for row in rows["orders"]}]
    assert arrived == ordered[:1] and arrived != ["2017-01"]


def test_an_account_never_changes_without_a_later_date(tables):
    history = account_history(*crm_input(tables), MONTHS)
    previous, changed = {}, Counter()
    for month, accounts in history.items():
        for account in accounts:
            before = previous.get(account["account_id"])
            if before is None:
                assert account["updated_at"] == account["onboarding_date"] and account["tier"] == "bronze"
            elif account != before:
                assert account["updated_at"] > before["updated_at"], account
                changed.update(column for column in ("tier", "account_manager", "status") if account[column] != before[column])
            assert f"{account['updated_at']:%Y-%m}" <= month
            previous[account["account_id"]] = account
    assert all(changed[column] for column in ("tier", "account_manager", "status"))


def test_the_history_ends_with_the_accounts_of_the_full_export(tables):
    orders, sales = crm_input(tables)
    assert account_history(orders, sales, MONTHS)["2018-12"] == generate(orders, sales)["crm_accounts"]


def test_an_account_opens_before_its_first_order(tables):
    orders, sales = crm_input(tables)
    purchased = {o.order_id: o.purchased_at.date() for o in orders}
    opened = {a["seller_id"]: a["onboarding_date"] for a in account_history(orders, sales, MONTHS)["2018-12"]}
    assert all(opened[sale.seller_id] < purchased[sale.order_id] for sale in sales)
