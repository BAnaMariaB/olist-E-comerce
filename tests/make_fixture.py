"""Write a small, made-up dataset with the same nine files and columns as the Olist download.

Automatic checks use it, because the real files are too large for the repository and their licence
restricts how they are shared. It contains every oddity of the real data that the models must handle.
The same seed always gives the same files.

Usage: python -m tests.make_fixture [--out data/fixture]
"""

import argparse
import csv
from datetime import datetime, timedelta
from pathlib import Path
from random import Random

from ingestion.sources import SOURCES

ORDERS, PEOPLE, SELLERS, PRODUCTS = 1500, 1250, 40, 120
START, END = datetime(2017, 1, 2, 9), datetime(2018, 8, 28, 18)
# Two of these have no translation in the source, as in the real file.
CATEGORIES = {"beleza_saude": "health_beauty", "cama_mesa_banho": "bed_bath_table", "esporte_lazer": "sports_leisure",
              "relogios_presentes": "watches_gifts", "pc_gamer": None, "portateis_cozinha_e_preparadores_de_alimentos": None}
PLACES = [("sao paulo", "SP", -23.55, -46.63), ("rio de janeiro", "RJ", -22.90, -43.20), ("salvador", "BA", -12.97, -38.50),
          ("belo horizonte", "MG", -19.92, -43.94), ("curitiba", "PR", -25.43, -49.27)]
STATUSES = {"delivered": 88, "shipped": 3, "canceled": 3, "unavailable": 2, "invoiced": 1, "processing": 1, "approved": 1, "created": 1}


def build():
    rng = Random(2018)
    # Ten zip prefixes per city. The last one of each city is missing from the geolocation file.
    zips = [(f"{n:05}", *PLACES[n % 5]) for n in range(1000, 1050)]
    data = {table: [] for table in SOURCES}

    for zip_code, city, state, latitude, longitude in zips[:-5]:
        for _ in range(4):
            data["geolocation"].append((zip_code, latitude + rng.uniform(-.05, .05), longitude + rng.uniform(-.05, .05), city, state))
    data["geolocation"].append((zips[0][0], 41.15, -8.61, "porto", "SP"))  # A point outside Brazil.
    data["geolocation"].append((zips[1][0], -22.9, -43.2, "rio", "RJ"))  # Another spelling.

    data["category_translation"] = [(name, english) for name, english in CATEGORIES.items() if english]
    for n in range(PRODUCTS):
        category = None if n % 20 == 0 else rng.choice(list(CATEGORIES))
        data["products"].append((f"product{n:03}", category, 40, 500, 2, rng.randint(100, 5000), 20, 10, 15))
    for n in range(SELLERS):
        zip_code, city, state, *_ = rng.choice(zips)
        data["sellers"].append((f"seller{n:02}", zip_code, city, state))

    for n in range(ORDERS):
        add_order(rng, data, n, zips)
    return data


def add_order(rng, data, n, zips):
    order, customer = f"order{n:04}", f"customer{n:04}"
    purchased = START + (END - START) * (n / (ORDERS - 1))
    status = rng.choices(list(STATUSES), weights=list(STATUSES.values()))[0]
    zip_code, city, state, *_ = rng.choice(zips)
    data["customers"].append((customer, f"person{rng.randrange(PEOPLE):04}", zip_code, city, state))

    promised = datetime.combine((purchased + timedelta(days=20)).date(), datetime.min.time())
    approved = purchased + timedelta(hours=2)
    carrier = delivered = None
    if status in ("delivered", "shipped"):
        carrier = purchased + timedelta(days=rng.uniform(1, 6))
    if status == "delivered":
        delivered = carrier + timedelta(days=rng.uniform(2, 17 if rng.random() < .9 else 30))
        if n % 100 == 0:
            delivered = promised + timedelta(hours=15)  # During the promised day: on time.
            carrier = purchased + timedelta(days=2)
        elif n % 100 == 1:
            carrier = purchased - timedelta(hours=5)  # Reached the carrier before the purchase.
        elif n % 100 == 2:
            delivered = None
    if status == "canceled" and n % 2:
        delivered = promised + timedelta(days=3)  # Canceled, yet dated.
    if status == "created":
        approved = None
    data["orders"].append((order, customer, status, purchased, approved, carrier, delivered, promised))

    total = 0
    if status not in ("created", "unavailable") and not (status == "invoiced" and n % 2):
        for item in range(1, rng.choice((1, 1, 1, 1, 2, 3)) + 1):
            price, freight = round(rng.uniform(5, 300), 2), round(rng.uniform(5, 60), 2)
            total += price + freight
            # The first 8 sellers stop halfway, so some accounts are inactive.
            seller = rng.randrange(0 if n < ORDERS / 2 else 8, SELLERS)
            data["order_items"].append((order, item, f"product{rng.randrange(PRODUCTS):03}", f"seller{seller:02}",
                                        purchased + timedelta(days=4), f"{price:.2f}", f"{freight:.2f}"))
    add_payments(rng, data, order, n, round(total or 50, 2))
    add_reviews(rng, data, order, n, delivered is not None and delivered.date() > promised.date(), delivered or promised)


def add_payments(rng, data, order, n, total):
    if n == 7:
        return  # One order without any payment.
    if n % 90 == 5:
        data["order_payments"].append((order, 1, "credit_card", 8, f"{total * 1.1:.2f}"))  # Paid more than the items.
    elif n % 15 == 0:
        voucher = round(total * rng.uniform(.1, .9), 2)
        data["order_payments"].append((order, 1, "voucher", 1, f"{voucher:.2f}"))
        data["order_payments"].append((order, 2, "credit_card", 2, f"{total - voucher:.2f}"))
    else:
        data["order_payments"].append((order, 1, rng.choice(("credit_card", "boleto", "debit_card")), 1, f"{total:.2f}"))


def add_reviews(rng, data, order, n, is_late, after):
    if n % 60 == 3:
        return
    created = datetime.combine((after + timedelta(days=1)).date(), datetime.min.time())
    score = rng.choice((1, 1, 2, 3)) if is_late else rng.choice((1, 3, 4, 5, 5, 5))
    comment = 'Chegou antes.\n\nRecomendo "muito".' if n % 9 == 0 else None
    # The same review id can belong to two orders.
    data["order_reviews"].append((f"review{n - (n % 80 == 4):04}", order, score, None, comment, created, created + timedelta(days=1)))
    if n % 50 == 6:  # Changed their mind the same day.
        data["order_reviews"].append((f"review{n:04}b", order, 6 - score, None, None, created, created + timedelta(days=2)))


def write(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for table, rows in build().items():
        with (folder / SOURCES[table].file).open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(SOURCES[table].columns)
            writer.writerows([value.replace(microsecond=0) if isinstance(value, datetime) else value for value in row] for row in rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Write the made-up dataset used by the automatic checks.")
    parser.add_argument("--out", type=Path, default=Path("data/fixture"))
    out = parser.parse_args().out
    write(out)
    print(f"Made-up dataset written to {out}")
