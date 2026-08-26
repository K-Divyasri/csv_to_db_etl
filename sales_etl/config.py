"""Configuration and logging.

Nothing secret lives in here. Anything that changes between machines (like the
database URL) comes from environment variables, which we read from a .env file
in development. That file is gitignored so passwords never end up on GitHub.
"""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

# Load variables from a .env file if one exists. In production (e.g. GitHub
# Actions) there's no .env; the variables are injected by the runner instead,
# and load_dotenv() just does nothing. Either way the code below is the same.
load_dotenv()

# Paths are resolved relative to the project root, not the current working
# directory, so the pipeline behaves the same no matter where you launch it.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_CSV = DATA_DIR / "raw" / "sales.csv"

# Where the cleaned data lands.
TABLE_NAME = "sales_clean"

# If DB_URL is set we use it (that's how you point at Neon/Postgres in the
# cloud). With nothing set, fall back to a local SQLite file so the project
# runs with zero setup on a fresh machine.
DB_URL = os.getenv("DB_URL") or f"sqlite:///{DATA_DIR / 'sales.db'}"


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure root logging once and hand back the pipeline's logger."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s  %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger("sales_etl")
