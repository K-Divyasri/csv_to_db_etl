"""Convenience entry point so you can just run `python run_pipeline.py`.

It does the same thing as `python -m sales_etl`. Having both is handy: the
module form is cleaner for scheduling, the script form is what most people
reach for first.
"""
from sales_etl.config import setup_logging
from sales_etl.pipeline import run

if __name__ == "__main__":
    setup_logging()
    run()
