"""Replay the Olist data month by month from an empty database, and check the result.

For every monthly batch: load the files into raw, take the dbt snapshot of the seller accounts, build and
test the models. The two fact tables only reprocess the orders that the batch touches.

At the end:
1. every order must be in the state that the original export gives;
2. both facts are rebuilt from scratch beside the replayed ones and compared row by row, both ways;
3. two batches are loaded and built a second time, which must change nothing.

It uses its own database, never the one behind the dashboards. The database is DELETED and created again.

Usage: python -m replay.run [--data-dir data/raw] [--batches 2017-10,2018-10] [--report docs/replay_check.md]
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import NamedTuple

import psycopg
from dbt.cli.main import dbtRunner
from psycopg import sql

from ingestion.load_raw import LoadError, load_batch
from replay.split import CRM_ONCE, Batch, SplitError, read, split

ROOT = Path(__file__).resolve().parent.parent
FACTS = ("fct_orders", "fct_order_items")
REBUILT = "rebuilt"  # Schema of the facts built from scratch.
HISTORY = "snapshots.crm_accounts_history"
# These tables arrive with the last batch, so nothing built on them can exist before.
NOT_YET = [f"source:crm.{table}+" for table in CRM_ONCE]


class ReplayError(Exception):
    """A step failed, or the replayed tables are not what they should be."""


class Month(NamedTuple):
    batch_id: str
    new_orders: int
    changed_orders: int
    reviews: int
    new_versions: int  # Account versions, first ones included
    orders: int  # Rows in fct_orders after the batch
    revenue: float
    seconds: float


class Dbt:
    """Runs dbt in this process, so that the project is read only once."""

    def __init__(self, project: Path, **variables):
        self.options = ["--project-dir", str(project), "--profiles-dir", str(project)]
        self.variables = variables
        parsed = dbtRunner().invoke(["--quiet", "parse", *self.options, "--vars", json.dumps(variables)])
        if not parsed.success:
            raise ReplayError(f"dbt cannot read the project: {parsed.exception}")
        self.runner = dbtRunner(manifest=parsed.result)

    def __call__(self, *command, **variables):
        done = self.runner.invoke(["--quiet", "--no-partial-parse", *command, *self.options,
                                   "--vars", json.dumps({**self.variables, **variables})])
        if not done.success:
            failed = [r.node.name for r in done.result or () if str(r.status) in ("error", "fail")]
            raise ReplayError(f"dbt {command[0]} failed: {done.exception or ', '.join(failed)}")


def build(dbt: Dbt, batch: Batch, is_last: bool):
    """Build and test. The unit tests do not depend on the data, so once at the end is enough."""
    skipped = [] if is_last else ["--exclude", *NOT_YET, "test_type:unit"]
    dbt("build", *skipped, batch_id=batch.batch_id)


def replay(conn, dbt: Dbt, batches: list[Batch]) -> list[Month]:
    months, versions_before = [], 0
    for batch in batches:
        started = time.monotonic()
        load_batch(conn, batch.folder, batch.batch_id, batch.sources)
        build(dbt, batch, batch == batches[-1])
        new, rows = conn.execute("""
            SELECT count(*) FILTER (WHERE first_batch = %(batch)s), count(*) FROM raw.orders
            JOIN (SELECT order_id, min(_batch_id) AS first_batch FROM raw.orders GROUP BY 1) f USING (order_id)
            WHERE _batch_id = %(batch)s""", {"batch": batch.batch_id}).fetchone()
        reviews, versions, orders, revenue = conn.execute(f"""
            SELECT (SELECT count(*) FROM raw.order_reviews WHERE _batch_id = %s), (SELECT count(*) FROM {HISTORY}),
                   count(*), coalesce(sum(revenue), 0) FROM marts.fct_orders""", [batch.batch_id]).fetchone()
        months.append(Month(batch.batch_id, new, rows - new, reviews, versions - versions_before, orders, revenue,
                            time.monotonic() - started))
        versions_before = versions
        print(f"{batch.batch_id}: {new:>6,} new orders, {rows - new:>6,} changed, {reviews:>6,} reviews, "
              f"{months[-1].new_versions:>5,} account versions, {months[-1].seconds:4.1f} s", flush=True)
    return months


def contents(conn, tables) -> dict[str, tuple]:
    """Row count and a fingerprint of every row. `_loaded_at` is the only column a second load may change."""
    result = {}
    for table in tables:
        schema, name = table.split(".")
        columns = [row[0] for row in conn.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema = %s AND table_name = %s "
            "AND column_name <> '_loaded_at' ORDER BY ordinal_position", [schema, name])]
        result[table] = conn.execute(sql.SQL("SELECT count(*), sum(hashtextextended(ROW({})::text, 0)::numeric) FROM {}").format(
            sql.SQL(", ").join(map(sql.Identifier, columns)), sql.Identifier(schema, name))).fetchone()
    return result


def load_again(conn, dbt: Dbt, batches: list[Batch]) -> int:
    """Load and build batches a second time, and return the number of tables compared."""
    # The snapshot sees the latest extract, so old batches must not disturb it either.
    tables = [f"raw.{table}" for batch in batches for table in batch.sources]
    tables = sorted({*tables, HISTORY, *(f"marts.{fact}" for fact in FACTS), "marts.dim_account"})
    before = contents(conn, tables)
    for batch in batches:
        load_batch(conn, batch.folder, batch.batch_id, batch.sources)
        dbt("build", "--exclude", "test_type:unit", batch_id=batch.batch_id)
    after = contents(conn, tables)
    if changed := [table for table in tables if before[table] != after[table]]:
        raise ReplayError(f"Loading {', '.join(b.batch_id for b in batches)} again changed {', '.join(changed)}.")
    return len(tables)


def compare_with_export(conn, data_dir: Path) -> int:
    """The latest state of every order must be the one in the original file. Return the number of orders."""
    exported = {tuple(value or None for value in order.values()) for order in read(data_dir, "orders")}
    replayed = conn.execute("""
        SELECT order_id, customer_id, order_status, purchased_at::text, approved_at::text, handed_to_carrier_at::text,
               delivered_at::text, estimated_delivery_at::text FROM staging.stg_orders""").fetchall()
    if len(replayed) != len(exported) or exported != set(replayed):
        raise ReplayError(f"{len(exported - set(replayed)):,} orders are not in their final state after the last batch.")
    return len(replayed)


def compare_with_rebuild(conn, project: Path) -> dict[str, tuple[int, int, int]]:
    """Build both facts from scratch in another schema. Return {fact: (rows, only replayed, only rebuilt)}."""
    Dbt(project, fact_schema=REBUILT)("run", "--full-refresh", "--select", *FACTS)
    result = {}
    for fact in FACTS:
        replayed, rebuilt = sql.Identifier("marts", fact), sql.Identifier(REBUILT, fact)
        # EXCEPT ALL also notices a row that is there twice.
        difference = sql.SQL("SELECT count(*) FROM (SELECT * FROM {} EXCEPT ALL SELECT * FROM {}) d")
        result[fact] = (conn.execute(sql.SQL("SELECT count(*) FROM {}").format(replayed)).fetchone()[0],
                        conn.execute(difference.format(replayed, rebuilt)).fetchone()[0],
                        conn.execute(difference.format(rebuilt, replayed)).fetchone()[0])
    return result


def new_database(name: str):
    if "replay" not in name:
        raise ReplayError(f"The replay deletes its database first, so its name must contain 'replay'. Got '{name}'.")
    with psycopg.connect(dbname="postgres", autocommit=True) as admin:
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))


def write_report(path: Path, months, exported, again, compared_tables, compared, late_rows, versions, seconds):
    lines = [
        "# Monthly replay: the evidence", "",
        "Written by `make replay`. Do not edit by hand. [monthly_replay.md](monthly_replay.md) explains the method.", "",
        "| Check | Result |", "|---|---|",
        f"| State of each order after the last batch, against the original export | {exported:,} orders, all equal |",
        *(f"| `{fact}`: replayed month by month, against one full rebuild | {rows:,} rows, {left} only in the replayed table, "
          f"{right} only in the rebuilt one |" for fact, (rows, left, right) in compared.items()),
        f"| {' and '.join(again)} loaded and built a second time | No row changed in the {compared_tables} tables compared |",
        f"| Orders carrying a date later than the end of their batch | {late_rows} |",
        f"| Tests run after each of the {len(months)} batches | No failure |", "",
        f"Whole replay: {seconds / 60:.1f} minutes. {versions}", "",
        "## Batch by batch", "",
        "*Changed orders* arrived in an earlier month and came back because they were approved, shipped or delivered. "
        "The account columns are synthetic.", "",
        "| Batch | New orders | Changed orders | Reviews | New account versions | Orders so far | Revenue so far, BRL |",
        "|---|---|---|---|---|---|---|",
        *(f"| {m.batch_id} | {m.new_orders:,} | {m.changed_orders:,} | {m.reviews:,} | {m.new_versions:,} | {m.orders:,} | {m.revenue:,.2f} |"
          for m in months), "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def run(data_dir: Path, out: Path, names: list[str] | None = None, project: Path = ROOT / "dbt", report: Path | None = None):
    started = time.monotonic()
    batches = split(data_dir, out, names)
    print(f"{len(batches)} batches written to {out}", flush=True)
    new_database(os.environ.get("PGDATABASE", ""))
    dbt = Dbt(project)
    with psycopg.connect(client_encoding="utf8", autocommit=True) as conn:
        months = replay(conn, dbt, batches)
        exported = compare_with_export(conn, data_dir)
        compared = compare_with_rebuild(conn, project)
        for fact, (rows, left, right) in compared.items():
            print(f"{fact}: {rows:,} rows, {left} only in the replayed table, {right} only in the rebuilt one")
        if any(left or right for _, left, right in compared.values()):
            raise ReplayError("The replayed facts differ from a full rebuild.")
        # One from the middle, which later batches have already corrected, and the last one.
        again = [batches[(len(batches) - 1) // 2], batches[-1]]
        compared_tables = load_again(conn, dbt, again)
        late_rows = conn.execute("""
            SELECT count(*) FROM raw.orders WHERE left(greatest(order_purchase_timestamp, order_approved_at,
                order_delivered_carrier_date, order_delivered_customer_date), 7) > _batch_id""").fetchone()[0]
        versions = "Synthetic accounts: {:,} versions of {:,} accounts, {:,} of them with more than one manager over time.".format(
            *conn.execute("""SELECT sum(n), count(*), count(*) FILTER (WHERE managers > 1) FROM (
                SELECT count(*) AS n, count(DISTINCT account_manager) AS managers FROM marts.dim_account GROUP BY account_id) a""").fetchone())
    if report:
        write_report(report, months, exported, [b.batch_id for b in again], compared_tables, compared, late_rows, versions, time.monotonic() - started)
    print(f"Loading {' and '.join(b.batch_id for b in again)} again changed nothing. {time.monotonic() - started:.0f} s in total.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Replay the Olist data month by month and check the result.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--out", type=Path, default=Path("data/batches"))
    parser.add_argument("--batches", help="Months at which a batch closes, such as 2017-10,2018-10. Default: every month.")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        run(args.data_dir, args.out, args.batches.split(",") if args.batches else None, report=args.report)
    except (ReplayError, SplitError, LoadError, psycopg.Error) as error:
        print(f"Replay stopped.\n{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
