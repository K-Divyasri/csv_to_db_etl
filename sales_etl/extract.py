"""The E in ETL: read the raw CSV into a DataFrame.

Extract is deliberately dumb. We don't clean anything here. The job is just to
get the bytes off disk and into memory, and to fail loudly if the file isn't
where we expect it. Everything we read in stays as strings/objects on purpose
so that transform.py owns all the type decisions in one place.
"""
import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger("sales_etl")


def extract(csv_path: Path) -> pd.DataFrame:
    if not Path(csv_path).exists():
        raise FileNotFoundError(
            f"No CSV at {csv_path}. Run generate_data.py first to create some "
            f"sample data, or drop a real export there."
        )

    # dtype=str: read every column as text. The raw file has blanks and mixed
    # formats, and letting pandas guess types here just hides problems we want
    # to handle explicitly in transform().
    df = pd.read_csv(csv_path, dtype=str)
    log.info("Extracted %d rows from %s", len(df), csv_path.name)
    return df
