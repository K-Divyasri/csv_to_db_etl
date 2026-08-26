"""Wire extract -> transform -> load together and report what happened.

This is the only place that knows about all three stages. Each stage stays
ignorant of the others, which is what lets you test and reason about them
separately.
"""
import logging

import pandas as pd
from sqlalchemy import create_engine

from . import config
from .extract import extract
from .load import load
from .transform import transform

log = logging.getLogger("sales_etl")


def run() -> int:
    """Run the full pipeline. Returns the number of rows loaded."""
    log.info("Starting sales ETL")
    log.info("Target database: %s", _safe_url(config.DB_URL))

    raw = extract(config.RAW_CSV)
    clean = transform(raw)
    rows = load(clean, config.DB_URL, config.TABLE_NAME)

    _print_summary(config.DB_URL, config.TABLE_NAME)
    log.info("Done. %d rows in '%s'", rows, config.TABLE_NAME)
    return rows


def _print_summary(db_url: str, table: str) -> None:
    """A tiny report so a run actually shows you something useful."""
    engine = create_engine(db_url)
    top = pd.read_sql(
        f"SELECT product, ROUND(SUM(revenue), 2) AS revenue "
        f"FROM {table} GROUP BY product ORDER BY revenue DESC",
        engine,
    )
    print("\nRevenue by product")
    print(top.to_string(index=False))
    print()


def _safe_url(url: str) -> str:
    """Never log a password. Show the host, hide the credentials."""
    if "@" in url:
        return url.split("@", 1)[0].rsplit(":", 1)[0] + ":***@" + url.split("@", 1)[1]
    return url
