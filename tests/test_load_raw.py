"""Loader tests, run against a throwaway database so loaded data is never touched."""

import shutil
from pathlib import Path

import psycopg
import pytest

from ingestion.check_download import build_report
from ingestion.load_raw import LoadError, load_batch
from ingestion.sources import SOURCES

FIXTURES = Path(__file__).parent / "fixtures"
TEST_DB = "olist_loader_test"


@pytest.fixture
def conn():
    with psycopg.connect(autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
        admin.execute(f"CREATE DATABASE {TEST_DB}")
        with psycopg.connect(dbname=TEST_DB, autocommit=True) as connection:
            yield connection
        admin.execute(f"DROP DATABASE {TEST_DB} WITH (FORCE)")


@pytest.fixture
def data_dir(tmp_path):
    """A copy of the fixture files that a test may damage."""
    return Path(shutil.copytree(FIXTURES, tmp_path / "raw"))


def row_counts(conn):
    return {t: conn.execute(f"SELECT count(*) FROM raw.{t}").fetchone()[0] for t in SOURCES}


def test_loading_the_same_batch_twice_changes_no_count(conn):
    first = load_batch(conn, FIXTURES, "b1")
    load_batch(conn, FIXTURES, "b1")
    assert row_counts(conn) == first


def test_a_second_batch_is_added_beside_the_first(conn):
    first = load_batch(conn, FIXTURES, "b1")
    load_batch(conn, FIXTURES, "b2")
    assert row_counts(conn) == {t: 2 * n for t, n in first.items()}


def test_values_stay_as_in_the_file(conn):
    load_batch(conn, FIXTURES, "b1")
    # Leading zeros survive, a comment keeps its line breaks, empty means null.
    assert conn.execute("SELECT customer_zip_code_prefix FROM raw.customers "
                        "WHERE customer_id = 'c1'").fetchone() == ("01001",)
    assert conn.execute("SELECT review_comment_title, review_comment_message "
                        "FROM raw.order_reviews WHERE review_id = 'r1'").fetchone() == (
        None, 'Ótimo, chegou antes.\n\nRecomendo "muito".')
    # The byte-order mark and Windows line endings leave no trace.
    assert conn.execute("SELECT product_category_name, product_category_name_english "
                        "FROM raw.category_translation").fetchone() == (
        "beleza_saude", "health_beauty")


def test_every_row_has_its_batch_columns(conn):
    load_batch(conn, FIXTURES, "b1")
    for table in SOURCES:
        assert conn.execute(f"SELECT count(*) FROM raw.{table} WHERE _batch_id <> 'b1' "
                            "OR _loaded_at IS NULL").fetchone() == (0,)


def test_tables_have_statistics_after_a_load(conn):
    load_batch(conn, FIXTURES, "b1")
    analyzed = {row[0] for row in conn.execute(
        "SELECT DISTINCT tablename FROM pg_stats WHERE schemaname = 'raw'")}
    assert analyzed == set(SOURCES)


def test_changed_columns_stop_the_load_and_change_nothing(conn, data_dir):
    before = load_batch(conn, FIXTURES, "b1")
    # Geolocation loads last, so eight tables have been replaced by then.
    path = data_dir / SOURCES["geolocation"].file
    path.write_text(path.read_text(encoding="utf-8").replace("geolocation_lat", "lat"),
                    encoding="utf-8")
    orders = data_dir / SOURCES["orders"].file
    orders.write_text("".join(orders.read_text().splitlines(keepends=True)[:-1]))
    with pytest.raises(LoadError, match="unexpected columns"):
        load_batch(conn, data_dir, "b1")
    assert row_counts(conn) == before


def test_missing_files_are_named(conn, data_dir):
    (data_dir / SOURCES["sellers"].file).unlink()
    with pytest.raises(LoadError, match="olist_sellers_dataset.csv"):
        load_batch(conn, data_dir, "b1")


def test_report_reads_one_batch_only(conn):
    load_batch(conn, FIXTURES, "b1")
    load_batch(conn, FIXTURES, "b2")
    report = build_report(conn, "b1")
    # 110.15 + 55.00 + 112.40 + 22.55; the cancelled order is left out.
    assert "| 300.10 | 3 | 4 |" in report
    assert "| orders | 4 |" in report
    assert "| products without category | 1 |" in report


def test_report_refuses_a_batch_that_is_not_loaded(conn):
    load_batch(conn, FIXTURES, "b1")
    with pytest.raises(LoadError, match="not loaded"):
        build_report(conn, "b2")
