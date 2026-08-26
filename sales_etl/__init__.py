"""sales_etl — a small, re-runnable ETL pipeline for daily sales CSVs.

Read a messy sales export, clean it, and load it into a database table.
The whole thing is built to be run again and again without making a mess
(see load.py for how we keep it idempotent).
"""

__version__ = "1.0.0"
