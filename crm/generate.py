"""Invent the CRM data that Olist does not have, and load it into `raw`.

EVERYTHING WRITTEN HERE IS SYNTHETIC. Only the Olist keys it refers to are real, and so are the
purchases that decide whether a campaign touch converted. The rates below are assumptions, explained
in docs/crm_generation_assumptions.md: change both together.

The same seed and the same Olist data always give the same files.

Usage: python -m crm.generate [--out data/crm] [--batch-id full_export]
"""

import argparse
import csv
import math
import sys
from bisect import bisect_right
from collections import Counter
from datetime import date, datetime, time, timedelta
from pathlib import Path
from random import Random
from statistics import NormalDist
from typing import NamedTuple

import psycopg

from ingestion.load_raw import DEFAULT_BATCH, LoadError, load_batch
from ingestion.sources import CRM_SOURCES

SEED = 20180903
RECENT_DAYS = 180  # A seller or customer without a purchase for this long is inactive.

# --- Accounts: one per seller ---
TIER_FROM_REVENUE = [("gold", 5000), ("silver", 1000), ("bronze", 0)]  # BRL over the last 90 days
ACCOUNT_MANAGERS = ["Ana Lima", "Bruno Costa", "Carla Dias", "Diego Rocha", "Elisa Melo", "Fabio Nunes"]
ONBOARDING_DAYS_BEFORE_FIRST_ORDER = (5, 60)

# --- Contacts: one per customer. Channel: (share of contacts, share who accept marketing) ---
ACQUISITION = {
    "organic search": (0.34, 0.50), "paid search": (0.24, 0.50), "social media": (0.18, 0.55),
    "email referral": (0.10, 0.75), "marketplace": (0.14, 0.60),
}

# --- Campaigns: each wave runs once per channel, on the same dates ---
WAVES = [
    ("Mother's Day 2017", date(2017, 5, 2)), ("Father's Day 2017", date(2017, 7, 31)),
    ("Black Friday 2017", date(2017, 11, 13)), ("Summer clearance 2018", date(2018, 1, 29)),
    ("Mother's Day 2018", date(2018, 4, 30)), ("Father's Day 2018", date(2018, 7, 16)),
]
CAMPAIGN_DAYS = 44
SENDING_DAYS = 10  # Sent early, so that everyone has at least a month to buy.


class Channel(NamedTuple):
    audience_share: float
    open_rate: float
    click_rate: float  # of those who opened
    fixed_brl: float
    brl_per_touch: float


CHANNELS = {
    "email": Channel(0.50, 0.22, 0.12, 400, 0.02),
    "SMS": Channel(0.30, 0.80, 0.05, 400, 0.10),
    "paid social": Channel(0.20, 0.45, 0.02, 400, 0.45),
}

# --- Support tickets ---
# Situation of the order: (chance of a ticket, {category: share})
TICKETS = {
    "canceled": (0.20, {"payment": 0.60, "delivery": 0.40}),
    "late": (0.30, {"delivery": 0.85, "product": 0.10, "payment": 0.05}),
    "low review": (0.15, {"product": 0.60, "delivery": 0.30, "payment": 0.10}),
    "other": (0.04, {"product": 0.45, "delivery": 0.30, "payment": 0.25}),
}
SECOND_TICKET = 0.08
SLA_HOURS = {"payment": 24, "delivery": 48, "product": 72}
BREACH_RATE = {"payment": 0.12, "delivery": 0.28, "product": 0.18}
# North and northeast, where the support team is assumed to be slower.
SLOW_STATES = set("AC AM AP PA RO RR TO AL BA CE MA PB PE PI RN SE".split())
SLOW_FACTOR = 1.4
CLOSING_SPREAD = 0.8
STUCK_RATE, STUCK_DAYS = 0.05, 120  # Share of tickets of the last 120 days that nobody has closed.
RESOLVED_RATE = 0.90

# --- Seller deals. Tier: (chance of each of three possible deals, win rate, typical amount in BRL) ---
DEALS = {"gold": (0.60, 0.45, 4000), "silver": (0.40, 0.35, 1500), "bronze": (0.20, 0.25, 600)}
AMOUNT_SPREAD = 0.4
DAYS_TO_PROPOSAL, DAYS_TO_DECISION = (5, 30), (7, 45)


class Order(NamedTuple):
    order_id: str
    person: str
    state: str
    status: str
    purchased_at: datetime
    delivered_at: datetime | None
    estimated_at: datetime
    review_score: int | None

    @property
    def counts(self):
        return self.status in ("delivered", "shipped", "invoiced", "processing", "approved")

    @property
    def is_late(self):
        return self.status == "delivered" and self.delivered_at is not None \
            and self.delivered_at.date() > self.estimated_at.date()


class Sale(NamedTuple):
    """What one seller sold in one order, in BRL."""
    seller_id: str
    order_id: str
    amount: float


def dice(table):
    """One generator per table, so that changing one table leaves the others as they were."""
    return Random(f"{SEED}-{table}")


def days_after(rng, moment, low, high):
    return moment + timedelta(seconds=round(rng.uniform(low, high) * 86400))


def pick(rng, shares):
    return rng.choices(list(shares), weights=list(shares.values()))[0]


def make_accounts(orders, sales, today):
    rng = dice("accounts")
    by_id = {order.order_id: order for order in orders}
    history = {}
    for sale in sales:
        history.setdefault(sale.seller_id, []).append((by_id[sale.order_id], sale.amount))

    accounts, last_sales = [], {}
    for number, (seller, sold) in enumerate(sorted(history.items()), start=1):
        counted = [(order.purchased_at.date(), amount) for order, amount in sold if order.counts]
        last_sale = max((day for day, _ in counted), default=None)
        recent = sum(amount for day, amount in counted if day > today - timedelta(days=90))
        first_order = min(order.purchased_at for order, _ in sold).date()
        account = {
            "account_id": f"ACC-{number:05}", "seller_id": seller,
            "tier": next(tier for tier, least in TIER_FROM_REVENUE if recent >= least),
            "onboarding_date": first_order - timedelta(days=rng.randint(*ONBOARDING_DAYS_BEFORE_FIRST_ORDER)),
            "account_manager": rng.choice(ACCOUNT_MANAGERS),
            "status": "active" if last_sale and last_sale > today - timedelta(days=RECENT_DAYS) else "inactive",
            "updated_at": today,
        }
        accounts.append(account)
        last_sales[account["account_id"]] = last_sale
    return accounts, last_sales


def make_contacts(people, purchases, today):
    rng = dice("contacts")
    shares = {channel: share for channel, (share, _) in ACQUISITION.items()}
    contacts = []
    for number, person in enumerate(people, start=1):
        channel = pick(rng, shares)
        bought = purchases.get(person)
        if not bought:
            stage = "prospect"
        elif bought[-1].date() <= today - timedelta(days=RECENT_DAYS):
            stage = "lapsed"
        else:
            stage = "new" if len(bought) == 1 else "active"
        contacts.append({
            "contact_id": f"CON-{number:06}", "customer_unique_id": person, "acquisition_channel": channel,
            "consent_marketing": rng.random() < ACQUISITION[channel][1], "lifecycle_stage": stage,
        })
    return contacts


def make_campaigns(contacts, purchases):
    rng = dice("campaigns")
    audience_shares = {name: channel.audience_share for name, channel in CHANNELS.items()}
    campaigns, touches = [], []
    for wave, start in WAVES:
        end = start + timedelta(days=CAMPAIGN_DAYS)
        opening, closing = datetime.combine(start, time()), datetime.combine(end, time())
        sent = Counter()
        ids = {name: f"CAM-{len(campaigns) + n:03}" for n, name in enumerate(CHANNELS, start=1)}
        for contact in contacts:
            bought = purchases.get(contact["customer_unique_id"])
            if not contact["consent_marketing"] or not bought or bought[0] >= opening:
                continue
            # The channel is drawn at random, so the three audiences of a wave are comparable.
            name = pick(rng, audience_shares)
            sent_at = opening + timedelta(days=rng.randrange(SENDING_DAYS), seconds=rng.randrange(9 * 3600, 20 * 3600))
            opened = rng.random() < CHANNELS[name].open_rate
            clicked = opened and rng.random() < CHANNELS[name].click_rate
            # Not invented: true when this person really bought again between the touch and the end.
            following = bisect_right(bought, sent_at)
            sent[name] += 1
            touches.append({
                "touch_id": f"TOU-{len(touches) + 1:07}", "campaign_id": ids[name], "contact_id": contact["contact_id"],
                "sent_at": sent_at, "opened": opened, "clicked": clicked,
                "converted": following < len(bought) and bought[following] < closing,
            })
        for name, channel in CHANNELS.items():
            campaigns.append({
                "campaign_id": ids[name], "name": f"{wave} - {name}", "channel": name, "start_date": start, "end_date": end,
                "budget_brl": f"{channel.fixed_brl + channel.brl_per_touch * sent[name]:.2f}",
            })
    return campaigns, touches


def situation(order):
    if order.status in ("canceled", "unavailable"):
        return "canceled"
    if order.is_late:
        return "late"
    return "low review" if order.review_score is not None and order.review_score <= 2 else "other"


def ticket_opening(rng, order, category):
    """A plausible moment for the ticket, always after the purchase."""
    if category == "payment":
        return days_after(rng, order.purchased_at, 0.1, 4)
    if category == "product":
        return days_after(rng, order.delivered_at, 0.5, 14)
    if order.delivered_at and not order.is_late:  # Asking where the parcel is.
        return days_after(rng, order.purchased_at, 0.5, max(1, (order.delivered_at - order.purchased_at).days))
    return days_after(rng, max(order.estimated_at, order.purchased_at), 1, 4)


def make_tickets(orders, contact_ids, now):
    rng = dice("tickets")
    tickets = []
    for order in orders:
        chance, categories = TICKETS[situation(order)]
        if rng.random() >= chance:
            continue
        category = pick(rng, categories)
        if category == "product" and (not order.delivered_at or order.delivered_at < order.purchased_at):
            category = "delivery"  # Nobody complains about a product they have not received.
        openings = [ticket_opening(rng, order, category)]
        if rng.random() < SECOND_TICKET:
            openings.append(days_after(rng, openings[0], 1, 15))
        for opened_at in openings:
            breach_rate = BREACH_RATE[category] * (SLOW_FACTOR if order.state in SLOW_STATES else 1)
            # The median closing time is set so that exactly this share of tickets passes the limit.
            median = SLA_HOURS[category] * math.exp(CLOSING_SPREAD * NormalDist().inv_cdf(breach_rate))
            closed_at = opened_at + timedelta(seconds=round(3600 * rng.lognormvariate(math.log(median), CLOSING_SPREAD)))
            stuck = rng.random() < STUCK_RATE and opened_at > now - timedelta(days=STUCK_DAYS)
            resolved = rng.random() < RESOLVED_RATE
            if opened_at > now:
                continue
            is_open = stuck or closed_at > now
            tickets.append({
                "ticket_id": f"TIC-{len(tickets) + 1:06}", "order_id": order.order_id, "contact_id": contact_ids[order.person],
                "category": category, "opened_at": opened_at, "closed_at": None if is_open else closed_at,
                "sla_hours": SLA_HOURS[category],
                "resolution_status": "open" if is_open else "resolved" if resolved else "unresolved",
            })
    return tickets


def make_opportunities(accounts, last_sales, today):
    rng = dice("opportunities")
    deals = []
    for account in accounts:
        chance, win_rate, typical = DEALS[account["tier"]]
        last_sale = last_sales[account["account_id"]]
        if last_sale is None:
            continue
        # No new deal once an inactive seller has stopped selling, so all its deals are decided by now.
        latest = today if account["status"] == "active" else last_sale
        for _ in range(3):
            if rng.random() >= chance:
                continue
            created = account["onboarding_date"] + timedelta(days=rng.randint(0, (latest - account["onboarding_date"]).days))
            proposed = created + timedelta(days=rng.randint(*DAYS_TO_PROPOSAL))
            decided = proposed + timedelta(days=rng.randint(*DAYS_TO_DECISION))
            decision = "won" if rng.random() < win_rate else "lost"
            stage = decision if decided <= today else "proposal" if proposed <= today else "prospect"
            deals.append({
                "opportunity_id": f"OPP-{len(deals) + 1:05}", "account_id": account["account_id"], "stage": stage,
                "amount_brl": f"{rng.lognormvariate(math.log(typical), AMOUNT_SPREAD):.2f}", "created_at": created,
                "close_date": decided if decided <= today else None, "owner": account["account_manager"],
            })
    return deals


def generate(orders, sales):
    """Return {table: rows}. The order of the input does not matter."""
    orders = sorted(orders)
    sales = sorted(sales)
    purchases = {}
    for order in orders:
        if order.counts:
            purchases.setdefault(order.person, []).append(order.purchased_at)
    for moments in purchases.values():
        moments.sort()
    # "Today" is the last purchase in the data, as in the RFM segments and the seller scorecard.
    now = max(moments[-1] for moments in purchases.values())

    accounts, last_sales = make_accounts(orders, sales, now.date())
    contacts = make_contacts(sorted({order.person for order in orders}), purchases, now.date())
    campaigns, touches = make_campaigns(contacts, purchases)
    contact_ids = {contact["customer_unique_id"]: contact["contact_id"] for contact in contacts}
    return {
        "crm_accounts": accounts, "crm_contacts": contacts, "crm_campaigns": campaigns, "crm_campaign_touches": touches,
        "crm_support_tickets": make_tickets(orders, contact_ids, now),
        "crm_opportunities": make_opportunities(accounts, last_sales, now.date()),
    }


def read_olist(conn, batch_id):
    orders = conn.execute("""
        SELECT o.order_id, c.customer_unique_id, c.customer_state, o.order_status, o.order_purchase_timestamp::timestamp,
               o.order_delivered_customer_date::timestamp, o.order_estimated_delivery_date::timestamp, r.review_score::int
        FROM raw.orders o JOIN raw.customers c USING (customer_id, _batch_id)
        LEFT JOIN (SELECT DISTINCT ON (order_id) order_id, review_score FROM raw.order_reviews WHERE _batch_id = %(batch)s
                   ORDER BY order_id, review_creation_date DESC, review_answer_timestamp DESC, review_id) r USING (order_id)
        WHERE _batch_id = %(batch)s""", {"batch": batch_id}).fetchall()
    sales = conn.execute("""
        SELECT seller_id, order_id, sum(price::numeric + freight_value::numeric)::float
        FROM raw.order_items WHERE _batch_id = %s GROUP BY 1, 2""", [batch_id]).fetchall()
    if not orders:
        raise LoadError(f"Batch '{batch_id}' is not loaded. Run `make load` first.")
    return [Order(*row) for row in orders], [Sale(*row) for row in sales]


def write_files(tables, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for table, source in CRM_SOURCES.items():
        with (folder / source.file).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, source.columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(tables[table])


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the synthetic CRM data and load it into raw.")
    parser.add_argument("--out", type=Path, default=Path("data/crm"))
    parser.add_argument("--batch-id", default=DEFAULT_BATCH)
    args = parser.parse_args()
    try:
        with psycopg.connect(client_encoding="utf8") as conn:
            write_files(generate(*read_olist(conn, args.batch_id)), args.out)
            counts = load_batch(conn, args.out, args.batch_id, CRM_SOURCES)
    except psycopg.errors.UndefinedTable:
        print("Nothing is loaded yet. Run `make load` first.", file=sys.stderr)
        return 1
    except (LoadError, psycopg.Error) as error:
        print(f"CRM data not loaded, nothing was changed.\n{error}", file=sys.stderr)
        return 1
    print(f"Synthetic CRM data written to {args.out} and loaded:")
    for table, count in counts.items():
        print(f"  raw.{table:<22}{count:>10,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
