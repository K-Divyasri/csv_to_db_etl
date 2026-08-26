"""The L in ETL: write the clean DataFrame into a database table.

The one thing worth understanding here is idempotency. If this pipeline runs
on a schedule and the same day's file gets processed twice (a retry, a manual
re-run, whatever), we must not end up with two copies of every row.

We get that for free by rebuilding the table each run with
if_exists="replace". It's the simplest correct option for a full daily load
like this. For huge tables you'd switch to an upsert/merge instead, but the
principle is the same: running twice leaves you in the same state as running
once.
"""
import logging

import pandas as pd
from sqlalchemy import create_engine, text

log = logging.getLogger("sales_etl")


def load(df: pd.DataFrame, db_url: str, table: str) -> int:
    engine = create_engine(db_url)

    df.to_sql(table, engine, if_exists="replace", index=False)

    # Read the row count straight back from the database as a sanity check.
    # If this number ever disagrees with len(df), something is wrong and you
    # want to know immediately.
    with engine.connect() as conn:
        rows = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()

    log.info("Loaded %d rows into '%s'", rows, table)
    return rows
