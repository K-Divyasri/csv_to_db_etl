"""The T in ETL: turn the messy raw rows into clean, typed data.

Each fix is its own small function. That keeps the logic readable and, more
importantly, testable — tests/test_transform.py exercises these one at a time.
The public entry point is transform(), which just chains them in order.

The rules encode real decisions about the data:
  - a missing quantity means "we don't know", and we treat that as 0 sold
  - a missing price makes a sale row useless, so we drop it
  - order_id is the natural key, so duplicates are decided on that alone
Change those rules and you change what "clean" means. That's a business
conversation, not a technical one.
"""
import logging

import pandas as pd

log = logging.getLogger("sales_etl")


def strip_text(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["customer"] = df["customer"].str.strip()
    df["product"] = df["product"].str.strip()
    return df


def parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # The source mixes 2024-03-05, 3/5/2024 and 05-Mar-2024 in one column.
    # format="mixed" lets pandas figure out each value; anything it can't
    # parse becomes NaT instead of blowing up the whole run.
    df["order_date"] = pd.to_datetime(
        df["order_date"], format="mixed", errors="coerce"
    )
    return df


def coerce_numbers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # Blanks and stray text become NaN here; we decide what to do with the
    # gaps in handle_missing(), not now.
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    return df


def handle_missing(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # No quantity recorded -> assume nothing was sold on that line.
    df["quantity"] = df["quantity"].fillna(0).astype(int)

    # No price -> we can't compute revenue, so the row is dead weight. Drop it
    # and say how many went, because silent data loss is how you get fired.
    before = len(df)
    df = df.dropna(subset=["price"])
    dropped = before - len(df)
    if dropped:
        log.info("Dropped %d rows with no price", dropped)
    return df


def drop_dupes(df: pd.DataFrame) -> pd.DataFrame:
    # Same order_id twice = the export double-counted it. Keep the first.
    before = len(df)
    df = df.drop_duplicates(subset=["order_id"], keep="first")
    removed = before - len(df)
    if removed:
        log.info("Removed %d duplicate orders", removed)
    return df


def add_revenue(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["revenue"] = (df["quantity"] * df["price"]).round(2)
    return df


def transform(df: pd.DataFrame) -> pd.DataFrame:
    start = len(df)
    df = (
        df.pipe(strip_text)
        .pipe(parse_dates)
        .pipe(coerce_numbers)
        .pipe(handle_missing)
        .pipe(drop_dupes)
        .pipe(add_revenue)
    )
    log.info("Transformed %d raw rows into %d clean rows", start, len(df))
    return df
