"""Lets you run the package directly: `python -m sales_etl`."""
from .config import setup_logging
from .pipeline import run

if __name__ == "__main__":
    setup_logging()
    run()
