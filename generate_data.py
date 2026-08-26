"""Make a messy sample sales file to practise on.

Real exports are never tidy, so this deliberately bakes in the problems you
have to handle: stray whitespace, three different date formats in one column,
missing quantities and prices, and a handful of duplicated orders.

    python generate_data.py

Writes data/raw/sales.csv. The seed is fixed so you get the same file every
time, which makes it easy to compare runs.
"""
import csv
import random
from pathlib import Path

OUT = Path(__file__).parent / "data" / "raw" / "sales.csv"
PRODUCTS = ["Widget", "Gadget", "Gizmo", "Doohickey", "Thingamajig"]
FIRST = ["Alex", "Sam", "Jordan", "Priya", "Wei", "Maria", "Tom", "Aisha", "Liam", "Nina"]
LAST = ["Smith", "Patel", "Chen", "Garcia", "Khan", "Brown", "Oconnor", "Park", "Silva", "Lee"]

DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%d-%b-%Y"]  # mixed on purpose


def random_date(rng: random.Random) -> str:
    # Some day in the last year, formatted inconsistently.
    import datetime as dt

    start = dt.date.today() - dt.timedelta(days=365)
    d = start + dt.timedelta(days=rng.randint(0, 365))
    return d.strftime(rng.choice(DATE_FORMATS))


def build_rows(rng: random.Random, n: int = 1000) -> list[dict]:
    rows = []
    for i in range(1, n + 1):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        qty = rng.randint(1, 20)
        price = round(rng.uniform(5, 100), 2)
        rows.append(
            {
                "order_id": i,
                "customer": f"  {name} ",  # padded with whitespace
                "product": rng.choice(PRODUCTS),
                "order_date": random_date(rng),
                "quantity": "" if rng.random() < 0.08 else qty,  # ~8% missing
                "price": "" if rng.random() < 0.05 else price,   # ~5% missing
            }
        )

    # Duplicate ~30 existing orders so dedupe has something to do.
    rows += [dict(rng.choice(rows)) for _ in range(30)]
    return rows


def main() -> None:
    rng = random.Random(42)
    rows = build_rows(rng)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows (with dupes and gaps) to {OUT}")


if __name__ == "__main__":
    main()
