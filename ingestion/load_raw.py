"""Load the nine Olist CSVs into the `raw` schema.

Every value stays text, exactly as in the file; casting happens in staging.
Loading a batch deletes that batch's rows first, so a re-run never duplicates.
All nine files load in one transaction: if one fails, nothing changes.

Usage: python -m ingestion.load_raw [--data-dir data/raw] [--batch-id full_export]
Connection settings come from the standard PG* environment variables.
"""

import argparse
import csv
import sys
from pathlib import Path

import psycopg
from psycopg import sql

from ingestion.sources import SOURCES, Source

DEFAULT_BATCH = "full_export"


class LoadError(Exception):
    """The files cannot be loaded as they are."""


def count_rows(path: Path, source: Source) -> int:
    """Check the header and count data rows, independently of Postgres.

    A plain line count would be wrong: review comments contain line breaks.
    """
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = tuple(next(reader, ()))
        if header != source.columns:
            raise LoadError(
                f"{path.name}: unexpected columns\n"
                f"  expected: {', '.join(source.columns)}\n"
                f"  found:    {', '.join(header)}")
        return sum(1 for _ in reader)


def load_table(conn, table: str, source: Source, path: Path, batch_id: str) -> int:
    expected = count_rows(path, source)
    target = sql.Identifier("raw", table)
    incoming = sql.Identifier(f"incoming_{table}")
    columns = sql.SQL(", ").join(map(sql.Identifier, source.columns))
    text_columns = sql.SQL(", ").join(
        sql.SQL("{} text").format(sql.Identifier(c)) for c in source.columns)

    conn.execute(sql.SQL(
        "CREATE TABLE IF NOT EXISTS {} ({}, _batch_id text NOT NULL, "
        "_loaded_at timestamptz NOT NULL DEFAULT now())"
    ).format(target, text_columns))
    conn.execute(sql.SQL("CREATE TEMP TABLE {} ({}) ON COMMIT DROP").format(
        incoming, text_columns))

    copy = sql.SQL("COPY {} ({}) FROM STDIN (FORMAT csv, HEADER true)").format(
        incoming, columns)
    # utf-8-sig drops the invisible byte-order mark some exports start with.
    with (path.open(encoding="utf-8-sig", newline="") as f,
          conn.cursor() as cur, cur.copy(copy) as stream):
        while chunk := f.read(1 << 20):
            stream.write(chunk)

    conn.execute(sql.SQL("DELETE FROM {} WHERE _batch_id = %s").format(target),
                 [batch_id])
    loaded = conn.execute(sql.SQL(
        "INSERT INTO {} ({}, _batch_id) SELECT {}, %s FROM {}"
    ).format(target, columns, columns, incoming), [batch_id]).rowcount

    if loaded != expected:
        raise LoadError(f"{path.name}: {expected} rows in the file, {loaded} loaded")

    # Without fresh statistics, a dbt build started right after the load can take
    # many minutes instead of seconds.
    conn.execute(sql.SQL("ANALYZE {}").format(target))
    return loaded


def load_batch(conn, data_dir: Path, batch_id: str, sources: dict[str, Source] = SOURCES) -> dict[str, int]:
    missing = [s.file for s in sources.values() if not (data_dir / s.file).is_file()]
    if missing:
        raise LoadError(f"Missing from {data_dir}:\n  " + "\n  ".join(missing))

    with conn.transaction():
        conn.execute("CREATE SCHEMA IF NOT EXISTS raw")
        return {
            table: load_table(conn, table, source, data_dir / source.file, batch_id)
            for table, source in sources.items()
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Load the Olist CSVs into raw.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--batch-id", default=DEFAULT_BATCH)
    args = parser.parse_args()

    try:
        with psycopg.connect(client_encoding="utf8") as conn:
            counts = load_batch(conn, args.data_dir, args.batch_id)
    except (LoadError, psycopg.Error, UnicodeDecodeError) as error:
        print(f"Load failed, nothing was changed.\n{error}", file=sys.stderr)
        return 1

    print(f"Batch '{args.batch_id}': rows in file = rows loaded for every table")
    for table, count in counts.items():
        print(f"  raw.{table:<22}{count:>10,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
