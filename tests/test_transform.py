"""Tests for the transform step.

These are the kind of tests worth writing: each one pins down a single cleaning
rule with a tiny handmade input. If someone later "improves" transform.py and
breaks the contract, one of these goes red.

Run them with:  pytest
"""
import pandas as pd
import pytest

from sales_etl import transform as T


@pytest.fixture
def messy():
    """A few rows containing every problem the real data has."""
    return pd.DataFrame(
        {
            "order_id": ["1", "2", "3", "3", "4"],   # 3 is duplicated
            "customer": ["  Sam Lee ", "Priya Patel", " Wei Chen", " Wei Chen", "Tom Brown"],
            "product": ["Widget", "Gadget", "Gizmo", "Gizmo", "Widget"],
            "order_date": ["2024-03-05", "3/5/2024", "05-Mar-2024", "05-Mar-2024", "nonsense"],
            "quantity": ["2", "", "4", "4", "1"],     # one missing
            "price": ["10.0", "20.0", "", "", "5.0"],  # row 3/dupe have no price
        }
    )


def test_whitespace_is_stripped(messy):
    out = T.strip_text(messy)
    assert out["customer"].tolist() == [
        "Sam Lee", "Priya Patel", "Wei Chen", "Wei Chen", "Tom Brown"
    ]


def test_mixed_dates_parse(messy):
    out = T.parse_dates(messy)
    assert str(out["order_date"].iloc[0].date()) == "2024-03-05"
    assert str(out["order_date"].iloc[1].date()) == "2024-03-05"
    assert str(out["order_date"].iloc[2].date()) == "2024-03-05"
    # garbage becomes NaT rather than raising
    assert pd.isna(out["order_date"].iloc[4])


def test_missing_quantity_becomes_zero(messy):
    out = T.handle_missing(T.coerce_numbers(messy))
    assert out["quantity"].iloc[1] == 0
    assert pd.api.types.is_integer_dtype(out["quantity"])


def test_missing_price_rows_are_dropped(messy):
    out = T.handle_missing(T.coerce_numbers(messy))
    # the two rows with no price (order_id 3 and its duplicate) are gone
    assert out["price"].isna().sum() == 0
    assert len(out) == 3


def test_duplicates_dropped_on_order_id():
    df = pd.DataFrame(
        {
            "order_id": ["7", "7"],
            "customer": ["A", "A"],
            "product": ["Widget", "Widget"],
            "quantity": [1, 1],
            "price": [9.0, 9.0],
        }
    )
    assert len(T.drop_dupes(df)) == 1


def test_revenue_is_quantity_times_price():
    df = pd.DataFrame({"quantity": [3], "price": [4.5]})
    out = T.add_revenue(df)
    assert out["revenue"].iloc[0] == 13.5


def test_full_transform_is_clean(messy):
    out = T.transform(messy)
    # no duplicate order ids, no missing prices, revenue present
    assert out["order_id"].is_unique
    assert out["price"].notna().all()
    assert "revenue" in out.columns
