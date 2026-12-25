"""CRM generator tests on made-up orders. No database needed."""

from datetime import datetime, timedelta
from random import Random

import pytest

from crm.generate import CAMPAIGN_DAYS, Order, Sale, generate
from ingestion.sources import CRM_SOURCES

START, END = datetime(2017, 1, 1, 10), datetime(2018, 9, 3, 9)


def make_orders():
    """3,000 orders from 1,500 people and 40 sellers, with every kind of order the rules look at."""
    rng = Random(1)
    orders, sales = [], []
    for n in range(3000):
        purchased = START + (END - START) * (n / 2999)
        status = rng.choice(["delivered"] * 12 + ["shipped", "canceled", "unavailable"])
        delivered = purchased + timedelta(days=rng.randint(2, 40)) if status == "delivered" else None
        orders.append(Order(f"o{n:04}", f"p{rng.randrange(1500):04}", rng.choice(["SP", "BA"]), status, purchased,
                            delivered, purchased + timedelta(days=25), rng.choice([None, 1, 2, 3, 4, 5])))
        # The first 10 sellers stop early, so there are inactive accounts.
        sales.append(Sale(f"s{rng.randrange(40) if n < 1500 else rng.randrange(10, 40):02}", f"o{n:04}", rng.uniform(20, 900)))
    return orders, sales


@pytest.fixture(scope="module")
def data():
    return make_orders()


@pytest.fixture(scope="module")
def crm(data):
    return generate(*data)


def test_the_same_orders_give_the_same_data_in_any_order(data, crm):
    orders, sales = data
    assert generate(orders[::-1], sales[::-1]) == crm


def test_every_table_has_the_columns_the_loader_expects(crm):
    assert set(crm) == set(CRM_SOURCES)
    for table, rows in crm.items():
        assert rows and all(tuple(row) == CRM_SOURCES[table].columns for row in rows)


def test_touches_follow_consent_first_purchase_and_campaign_dates(data, crm):
    contacts = {c["contact_id"]: c for c in crm["crm_contacts"]}
    campaigns = {c["campaign_id"]: c for c in crm["crm_campaigns"]}
    bought = {}
    for order in data[0]:
        if order.counts:
            bought.setdefault(order.person, []).append(order.purchased_at)
    for touch in crm["crm_campaign_touches"]:
        contact, campaign = contacts[touch["contact_id"]], campaigns[touch["campaign_id"]]
        purchases = bought[contact["customer_unique_id"]]
        assert contact["consent_marketing"]
        assert min(purchases) < touch["sent_at"]
        assert campaign["start_date"] <= touch["sent_at"].date() < campaign["end_date"]
        assert touch["opened"] or not touch["clicked"]
        end = datetime.combine(campaign["end_date"], datetime.min.time())
        assert touch["converted"] == any(touch["sent_at"] < p < end for p in purchases)
    assert any(touch["converted"] for touch in crm["crm_campaign_touches"])


def test_a_contact_gets_one_channel_per_wave(crm):
    starts = {c["campaign_id"]: c["start_date"] for c in crm["crm_campaigns"]}
    pairs = [(t["contact_id"], starts[t["campaign_id"]]) for t in crm["crm_campaign_touches"]]
    assert len(pairs) == len(set(pairs))
    waves = sorted(set(starts.values()))
    assert all(later - earlier > timedelta(days=CAMPAIGN_DAYS) for earlier, later in zip(waves, waves[1:]))


def test_tickets_open_after_the_purchase_and_nothing_is_dated_after_the_data(data, crm):
    orders = {order.order_id: order for order in data[0]}
    now = max(order.purchased_at for order in data[0] if order.counts)
    for ticket in crm["crm_support_tickets"]:
        assert orders[ticket["order_id"]].purchased_at < ticket["opened_at"] <= now
        assert (ticket["closed_at"] is None) == (ticket["resolution_status"] == "open")
        assert ticket["closed_at"] is None or ticket["opened_at"] < ticket["closed_at"] <= now


def test_inactive_sellers_have_no_open_deal(crm):
    status = {a["account_id"]: a["status"] for a in crm["crm_accounts"]}
    assert set(status.values()) == {"active", "inactive"}
    for deal in crm["crm_opportunities"]:
        is_open = deal["stage"] in ("prospect", "proposal")
        assert is_open == (deal["close_date"] is None)
        assert not is_open or status[deal["account_id"]] == "active"
