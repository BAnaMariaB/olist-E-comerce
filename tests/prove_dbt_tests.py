"""Prove that every dbt test can fail, and write docs/test_proof.md.

A test that has never failed proves nothing. This script works on throwaway copies of the made-up
dataset, never on the real warehouse:

1. Breakages. Each one puts a realistic mistake in a copy of the project, or a bad row in a copy of
   the raw data. The build must then fail in the named tests.
2. Column tests (unique, not_null, accepted_values, relationships). Each one runs once on a good
   copy of its table, where it must pass, and once with a single bad value, where it must fail.

3. The monthly replay. Each mistake goes into a copy of the project, and two batches are loaded with it.
   The comparison at the end must then fail.

4. Who can read what. Each mistake opens or closes too much, and `security.check` must then fail.

It stops with an error if any test was never seen failing, so a new test needs its own proof.

Run with `make prove`, or in CI after `dbt build` on the made-up dataset.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "docs" / "test_proof.md"
BASE = os.environ.get("PGDATABASE", "olist_ci")


class Breakage(NamedTuple):
    mistake: str
    must_fail: tuple[str, ...]
    file: str = ""  # Under dbt/models. Empty when the raw data is broken instead.
    old: str = ""
    new: str = ""
    bad_data: str = ""


INT, MART = "intermediate/", "marts/"
STATUS_LIST = "('delivered', 'shipped', 'invoiced', 'processing', 'approved')"

BREAKAGES = [
    Breakage("`approved` is left out of the revenue statuses", ("order_flags_follow_status_and_dates", "revenue_matches_raw"),
             INT + "int_orders.sql", STATUS_LIST, STATUS_LIST.replace(", 'approved'", "")),
    Breakage("Late compares times instead of days", ("order_flags_follow_status_and_dates",),
             INT + "int_orders.sql", "delivered_at::date > estimated_delivery_at::date", "delivered_at > estimated_delivery_at"),
    Breakage("The delivery days of an undelivered order become 0", ("order_revenue_and_delivery_days",),
             MART + "fct_orders.sql", "'orders.purchased_at', 'orders.delivered_at'",
             "'orders.purchased_at', 'coalesce(orders.delivered_at, orders.purchased_at)'"),
    Breakage("The first review is kept instead of the latest", ("latest_review_wins_and_ties_go_to_the_later_answer",),
             INT + "int_order_latest_review.sql", "review_created_at desc", "review_created_at asc"),
    Breakage("A score of 3 counts as a bad experience", ("at_risk_needs_a_counted_order_and_a_bad_experience",),
             MART + "fct_orders.sql", "coalesce(reviews.review_score, 5) <= 2)\n", "coalesce(reviews.review_score, 5) <= 3)\n"),
    Breakage("Canceled orders count as purchases", ("canceled_orders_are_not_purchases",),
             INT + "int_customer_purchases.sql", "where orders.is_revenue_status = 1", "where true"),
    Breakage("One order is enough to be a repeat customer", ("repeat_customers_need_two_counted_orders",),
             MART + "dim_customer.sql", "coalesce(purchases.purchase_count, 0) >= 2", "coalesce(purchases.purchase_count, 0) >= 1"),
    Breakage("The freight ratio divides by price plus freight", ("freight_ratio_and_item_revenue",),
             MART + "fct_order_items.sql", "nullif(items.price, 0)", "nullif(items.price + items.freight_value, 0)"),
    Breakage("Payments are joined without adding them up per order", ("each_order_has_one_payment_row", "joins_keep_every_row", "revenue_matches_raw"),
             INT + "int_order_payment_totals.sql", "group by order_id", "group by order_id, payment_number"),
    Breakage("Only the largest payment of an order is kept", ("each_order_has_one_payment_row", "payments_match_raw"),
             INT + "int_order_payment_totals.sql", "sum(payment_value)", "max(payment_value)"),
    Breakage("Only the dearest item of an order is kept", ("order_revenue_matches_its_items", "revenue_matches_raw"),
             INT + "int_order_item_totals.sql", "sum(price)", "max(price)"),
    Breakage("The geolocation file is joined without removing its repeated zip codes", ("each_zip_prefix_has_one_place", "joins_keep_every_row"),
             INT + "int_zip_places.sql", "select distinct on (zip_code_prefix)", "select"),
    Breakage("Points outside Brazil are kept", ("points_outside_brazil_do_not_move_a_zip_prefix",),
             INT + "int_zip_coordinates.sql", "where latitude between -34 and 5.5", "where latitude between -90 and 90 or true"),
    Breakage("Products without a category are dropped", ("seller_and_category_revenue_matches_orders", "joins_keep_every_row"),
             MART + "fct_category_orders.sql", "using (product_id)\n", "using (product_id)\n    where products.category <> 'unknown'\n"),
    Breakage("Handing over exactly at the limit counts as late", ("sellers_share_the_outcome_but_not_the_revenue",),
             MART + "fct_seller_orders.sql", "coalesce(orders.handed_to_carrier_at > ", "coalesce(orders.handed_to_carrier_at >= "),
    Breakage("Sellers who left are ranked", ("priority_rank_skips_small_and_inactive_sellers",),
             MART + "seller_scorecard.sql", "when is_rankable = 1 and is_active = 1", "when is_rankable = 1"),
    Breakage("Closing a ticket exactly at the limit is a breach", ("sla_breach_and_return_window",),
             MART + "fct_support_tickets.sql", "closed_at > sla_deadline_at", "closed_at >= sla_deadline_at"),
    Breakage("Customers count as at risk after 90 days", ("at_risk_customers_are_away_and_unhappy",),
             MART + "dim_customer.sql", ">= 180", ">= 90"),
    Breakage("Touches that nobody opened are dropped", ("crm_marts_keep_every_raw_row",),
             MART + "fct_campaign_touches.sql", "using (contact_id)", "using (contact_id)\nwhere touches.is_opened = 1"),
    Breakage("A mart column is renamed", ("contract on fct_orders",),
             MART + "fct_orders.sql", "as is_low_review", "as is_bad_review"),
    Breakage("A mart column changes type", ("contract on dim_seller",),
             MART + "dim_seller.sql", ">= 30)::integer", ">= 30)::text"),
    Breakage("Every item counts as heavy freight", ("freight_adds_up_per_category",),
             MART + "fct_category_orders.sql", "sum(items.is_high_freight)", "count(items.is_high_freight)"),
    Breakage("A fact table is built without its access rule", ("every_mart_has_an_access_rule",),
             MART + "fct_seller_orders.sql", """, post_hook="{{ restrict_to_region('delivery_state') }}\"""", ""),
    # One bad row each, so the tests on business rules cannot pass by luck.
    Breakage("A touch is marked as converted without a purchase", ("crm_conversions_are_real_purchases",),
             bad_data="update raw.crm_campaign_touches set converted = 'True' where touch_id = (select min(touch_id) from raw.crm_campaign_touches where converted = 'False')"),
    Breakage("A contact who received campaigns has not accepted marketing", ("crm_touches_need_consent_and_a_first_purchase",),
             bad_data="update raw.crm_contacts set consent_marketing = 'False' where contact_id = (select min(contact_id) from raw.crm_campaign_touches)"),
    Breakage("A ticket opens before its order", ("crm_tickets_follow_their_order",),
             bad_data="update raw.crm_support_tickets set opened_at = '2016-01-01' where ticket_id = (select min(ticket_id) from raw.crm_support_tickets)"),
    Breakage("An open deal has a close date", ("crm_open_deals_need_an_active_seller",),
             bad_data="update raw.crm_opportunities set close_date = '2018-08-28' where opportunity_id = (select min(opportunity_id) from raw.crm_opportunities where close_date is null)"),
    Breakage("An account starts after its first sale", ("crm_accounts_match_seller_activity",),
             bad_data="update snapshots.crm_accounts_history set onboarding_date = '2018-08-01' where account_id = (select min(account_id) from raw.crm_accounts)"),
    Breakage("An account version starts one moment too late", ("items_get_the_account_version_of_their_purchase",),
             MART + "fct_order_items.sql", "purchased_at >= accounts.valid_from", "purchased_at > accounts.valid_from"),
    Breakage("The first account version starts at its first change instead of its first day",
             ("crm_account_versions_have_no_gap_or_overlap", "crm_items_have_one_account_version"),
             MART + "dim_account.sql", "= 1 then onboarding_date", "= 1 then dbt_valid_from"),
    Breakage("An account changes, but its date of change does not", ("crm_current_accounts_match_the_latest_extract",),
             bad_data="update raw.crm_accounts set tier = 'gold' where account_id = (select min(account_id) from raw.crm_accounts where tier = 'bronze')"),
    Breakage("A monthly batch contains a date from a later month", ("monthly_batches_know_nothing_later",),
             bad_data="update raw.orders set _batch_id = '2017-01' where order_id = (select max(order_id) from raw.orders)"),
]

# Mistakes that only show when data arrives in several batches. `must_fail` is what the replay must answer.
DIFFERS, NOT_FINAL = "The replayed facts differ from a full rebuild.", "orders are not in their final state after the last batch."
CHANGED, UNION = "../macros/only_changed_orders.sql", "    union\n    select order_id from {{ source('raw', 'order_reviews') }} where _batch_id = {{ batch }}\n"
REPLAY_BREAKAGES = [
    Breakage("A review that arrives later does not update its order", (DIFFERS,), CHANGED, UNION, ""),
    Breakage("An order whose status changes is not processed again", (DIFFERS,),
             CHANGED, "    select order_id from {{ source('raw', 'orders') }} where _batch_id = {{ batch }}\n    union\n", ""),
    Breakage("Staging keeps the first version of an order instead of the latest", (NOT_FINAL,),
             "staging/stg_orders.sql", "{{ latest_version('orders', ['order_id']) }}",
             "select distinct on (order_id) * from {{ source('raw', 'orders') }} order by order_id asc, _batch_id asc"),
]

# Mistakes in the access rules that leave every table with a policy. `must_fail` is what `security.check` must answer.
SECURITY_BREAKAGES = [
    Breakage("The access rule of the customers lets every row through", ("does not see exactly its own rows of dim_customer",),
             MART + "dim_customer.sql", "restrict_to_region('state')", "restrict_rows('true')"),
    Breakage("The seller scorecard, which adds up all regions, is opened to the regional teams", ("can read marts.seller_scorecard",),
             MART + "seller_scorecard.sql", "-- One row per seller with at least one counted order, over the whole period.\n",
             "{{ config(grants={'+select': ['marts_regional']}) }}\n"),
    Breakage("Head office is missing one region", ("head_office does not see all of fct_orders",),
             bad_data="delete from marts.security_user_region where database_role = 'head_office' and region = 'South'"),
]
REPLAY = """
import sys
from pathlib import Path
from replay.run import run
run(Path("data/fixture"), Path(sys.argv[1]), ["2017-10", "2018-10"], Path(sys.argv[2]))
"""


def connect(database):
    return psycopg.connect(dbname=database, autocommit=True)


# Runs several dbt commands in one process, so that the project is read only once.
DBT = """
import json, sys
from dbt.cli.main import dbtRunner
manifest = dbtRunner().invoke(["--quiet", "parse"]).result
for command in json.loads(sys.argv[1]):
    done = dbtRunner(manifest=manifest).invoke(["--quiet", *command, "--threads", "2"])
    if done.exception:
        sys.exit(str(done.exception))
    print("RESULT", json.dumps({r.node.unique_id: str(r.status) for r in done.result.results}))
"""


def dbt(project, database, *commands):
    """Run dbt commands and return {unique_id: status} for each."""
    done = subprocess.run([sys.executable, "-c", DBT, json.dumps(commands)], cwd=project, env={**os.environ, "PGDATABASE": database},
                          capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"dbt could not run in {project.name}:\n{done.stdout[-3000:]}{done.stderr[-3000:]}")
    return [json.loads(line.removeprefix("RESULT ")) for line in done.stdout.splitlines() if line.startswith("RESULT ")]


def short(unique_id):
    kind, _, rest = unique_id.split(".", 2)
    return rest.split(".")[-1] if kind == "unit_test" else rest.split(".")[0]


def failing(statuses):
    """Names of the tests that caught something, and contracts that stopped a model."""
    broken = set()
    for unique_id, status in statuses.items():
        if unique_id.startswith("model.") and status == "error":
            broken.add(f"contract on {short(unique_id)}")
        elif not unique_id.startswith("model.") and status in ("fail", "warn"):
            broken.add(short(unique_id))
    return broken


def copy_project(folder):
    project = Path(shutil.copytree(ROOT / "dbt", folder, ignore=shutil.ignore_patterns("logs", "target")))
    return project


def broken_copy(breakage, folder):
    project = copy_project(folder)
    if breakage.file:
        path = project / "models" / breakage.file
        text = path.read_text(encoding="utf-8")
        if text.count(breakage.old) != 1:
            raise SystemExit(f"'{breakage.mistake}' no longer fits {breakage.file}. Update tests/prove_dbt_tests.py.")
        path.write_text(text.replace(breakage.old, breakage.new), encoding="utf-8")
    return project


def try_replay_breakage(number, breakage, folder):
    """Return True when the replay stops with the expected message."""
    database = f"{BASE}_replay_proof_{number}"
    project = broken_copy(breakage, folder / f"replay{number}")
    done = subprocess.run([sys.executable, "-c", REPLAY, str(folder / f"batches{number}"), str(project)], cwd=ROOT,
                          env={**os.environ, "PGDATABASE": database}, capture_output=True, text=True)
    with connect("postgres") as admin:
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(database)))
    return done.returncode != 0 and breakage.must_fail[0] in done.stderr


def try_security_breakage(number, breakage, folder):
    """Return True when the security check stops with the expected message."""
    database = f"{BASE}_security_proof_{number}"
    project = broken_copy(breakage, folder / f"security{number}")
    with connect("postgres") as admin:
        name = sql.Identifier(database)
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
        admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(name, sql.Identifier(BASE)))
        try:
            if breakage.bad_data:
                with connect(database) as connection:
                    if connection.execute(breakage.bad_data).rowcount != 1:
                        raise SystemExit(f"'{breakage.mistake}' changed no row.")
            else:
                dbt(project, database, ["run", "--full-refresh", "--select", Path(breakage.file).stem])
            done = subprocess.run([sys.executable, "-m", "security.check"], cwd=ROOT, env={**os.environ, "PGDATABASE": database},
                                  capture_output=True, text=True)
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(name))
    return done.returncode != 0 and breakage.must_fail[0] in done.stderr


def try_breakage(number, breakage, folder):
    database = f"{BASE}_proof_{number}"
    project = broken_copy(breakage, folder / str(number))
    with connect("postgres") as admin:
        name = sql.Identifier(database)
        admin.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
        admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(name, sql.Identifier(BASE)))
        try:
            if breakage.bad_data:
                with connect(database) as connection:
                    if connection.execute(breakage.bad_data).rowcount != 1:
                        raise SystemExit(f"'{breakage.mistake}' changed no row.")
            # The column tests are proven one by one elsewhere. Without them, a breakage takes half the time.
            ran, tested = dbt(project, database, ["run", "--full-refresh"], ["test", "--select", "test_type:singular", "test_type:unit"])
            contracts = {name for name in failing(ran) if name.startswith("contract")}
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(name))
    return contracts or failing(tested)


def column_test_proofs(manifest):
    """Run each generic test on a good and on a bad copy of its table. Return the names that did not react."""
    useless, count = [], {}
    with connect(BASE) as connection:
        for node in manifest["nodes"].values():
            if node["resource_type"] != "test" or not node.get("test_metadata"):
                continue
            kind, column = node["test_metadata"]["name"], sql.Identifier(node["column_name"])
            relation = manifest["nodes"][node["attached_node"]]["relation_name"]
            query = node["compiled_code"].replace(relation, "pg_temp.tried")
            with connection.transaction(force_rollback=True):
                connection.execute(f"create temp table tried as select * from {relation}")
                good = len(connection.execute(query).fetchall())
                one = sql.SQL("ctid = (select ctid from tried where {} is not null limit 1)").format(column)
                if kind == "unique":
                    change = sql.SQL("insert into tried select * from tried where {}").format(one)
                else:
                    is_date = connection.execute(sql.SQL("select pg_typeof({})::text from tried limit 1").format(column)).fetchone()[0] == "date"
                    bad = {"not_null": None, "accepted_values": "99", "relationships": "1900-01-01" if is_date else "missing"}[kind]
                    change = sql.SQL("update tried set {} = {} where {}").format(column, sql.Literal(bad), one)
                changed = connection.execute(change).rowcount
                caught = len(connection.execute(query).fetchall())
            count[kind] = count.get(kind, 0) + 1
            if good or changed != 1 or not caught:
                useless.append(node["name"])
    return useless, count


def main():
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        project = copy_project(folder / "base")
        base = failing(*dbt(project, BASE, ["build"], ["compile"])[:1])
        manifest = json.loads((project / "target" / "manifest.json").read_text())
        if wrong := {name for name in base if not name.startswith("warn_")}:
            raise SystemExit(f"The project fails before anything is broken: {', '.join(sorted(wrong))}")

        useless, count = column_test_proofs(manifest)
        with ThreadPoolExecutor(4) as pool:
            replays = [pool.submit(try_replay_breakage, *pair, folder) for pair in enumerate(REPLAY_BREAKAGES)]
            secured = [pool.submit(try_security_breakage, *pair, folder) for pair in enumerate(SECURITY_BREAKAGES)]
            caught = list(pool.map(lambda pair: try_breakage(*pair, folder), enumerate(BREAKAGES)))
            replays = [replay.result() for replay in replays]
            secured = [security.result() for security in secured]

    generic = {node["name"] for node in manifest["nodes"].values() if node["resource_type"] == "test" and node.get("test_metadata")}
    written = {node["name"] for node in manifest["nodes"].values() if node["resource_type"] == "test"} - generic
    unit = {node["name"] for node in manifest["unit_tests"].values()}
    seen = base.union(*caught)
    problems = [f"never failed: {name}" for name in sorted((written | unit) - seen)]
    problems += [f"does not react to a bad value: {name}" for name in useless]
    lines = []
    for breakage, broken in zip(BREAKAGES, caught):
        if missed := set(breakage.must_fail) - broken:
            problems.append(f"'{breakage.mistake}' was not caught by {', '.join(sorted(missed))}")
        named = ", ".join(f"`{name}`" for name in breakage.must_fail)
        others = len(broken - set(breakage.must_fail) - base)
        lines.append(f"| {breakage.mistake} | {'raw data' if breakage.bad_data else f'`{Path(breakage.file).name}`'} | {named} | {others or ''} |")

    problems += [f"'{breakage.mistake}' did not stop the replay" for breakage, stopped in zip(REPLAY_BREAKAGES, replays) if not stopped]
    replay_lines = [f"| {b.mistake} | `{Path(b.file).name}` | {b.must_fail[0] if b.must_fail[0][0].isupper() else '... ' + b.must_fail[0]} |"
                    for b in REPLAY_BREAKAGES]

    problems += [f"'{breakage.mistake}' did not stop the security check" for breakage, stopped in zip(SECURITY_BREAKAGES, secured) if not stopped]
    security_lines = [f"| {b.mistake} | {'`security_user_region`' if b.bad_data else f'`{Path(b.file).name}`'} | ... {b.must_fail[0]} |" for b in SECURITY_BREAKAGES]

    if problems:
        raise SystemExit("Not proven:\n  " + "\n  ".join(problems))
    REPORT.write_text("\n".join([
        "# Proof that the tests can fail", "",
        "Written by `make prove`, on throwaway copies of a small made-up dataset. It stops with an error if one test was never seen failing.", "",
        f"- **{len(written)} tests on business rules and {len(unit)} unit tests:** each one failed at least once below, or gives a warning on oddities put in the dataset on purpose.",
        f"- **{len(generic)} column tests** ({', '.join(f'{number} {kind}' for kind, number in sorted(count.items()))}): "
        "each one passed on a good copy of its table, then failed after one value was made wrong.", "",
        "## Mistakes put in on purpose", "",
        "| Mistake | Where | Caught by | Other rule or unit tests that also failed |", "|---|---|---|---|", *lines, "",
        "A contract is the list of columns and types that each mart promises. It stops the build before any test runs.", "",
        "## Mistakes in the monthly replay", "",
        "These only show when the data arrives in several batches. Each one was loaded in two batches, and `make replay-check` stopped:", "",
        "| Mistake | Where | What the replay answered |", "|---|---|---|", *replay_lines, "",
        "## Mistakes in who can read what", "",
        "These leave the data right, so no dbt test notices them. `security/check.py` signs in as each role, and stopped:", "",
        "| Mistake | Where | What the check answered |", "|---|---|---|", *security_lines, "",
        "## Warnings", "",
        "These tests report known oddities of the source. They warn and do not stop the build. The made-up dataset contains each oddity, so each one fires there too:", "",
        *(f"- `{name}`" for name in sorted(base)), "",
    ]), encoding="utf-8")
    print(f"{len(BREAKAGES) + len(REPLAY_BREAKAGES) + len(SECURITY_BREAKAGES)} mistakes caught, {len(written) + len(unit) + len(generic)} tests seen failing. Report: {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
