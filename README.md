# Sales ETL

A small ETL pipeline that takes a messy daily sales CSV, cleans it, and loads
it into a database table. It's built to be run on a schedule without making a
mess: run it once or run it ten times, you end up with the same clean table.

This started as my first proper data-engineering project. The dataset is fake,
but the problems in it are real ones: inconsistent dates, missing values,
duplicate rows. Handling that mess is most of the job.

## What it does

```
data/raw/sales.csv  ──►  extract  ──►  transform  ──►  load  ──►  sales_clean table
   (messy export)        read it       clean it       write it      (SQLite or Postgres)
```

- **Extract** (`sales_etl/extract.py`) reads the CSV, everything as text.
- **Transform** (`sales_etl/transform.py`) strips whitespace, parses the three
  different date formats, fixes types, fills missing quantities with 0, drops
  rows with no price, removes duplicate orders, and works out revenue.
- **Load** (`sales_etl/load.py`) writes the result to a table called
  `sales_clean`. It rebuilds the table each run, so re-running never duplicates
  data (this is the "idempotency" bit interviewers like to ask about).

## Run it

You need Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python generate_data.py               # makes data/raw/sales.csv
python run_pipeline.py                # or: python -m sales_etl
```

With no configuration it loads into a local SQLite file at `data/sales.db`,
nothing to install, nothing to sign up for. You'll see logs for rows dropped
and duplicates removed, then a small revenue-by-product summary.

Check the result:

```powershell
python -c "import pandas as pd; from sqlalchemy import create_engine; print(pd.read_sql('select * from sales_clean limit 5', create_engine('sqlite:///data/sales.db')))"
```

Or open `data/sales.db` in any SQLite viewer and run the queries in
`sql/analysis.sql`.

## Load into cloud Postgres instead

The same code loads into Postgres without any changes, you just point it at a
real database. I use [Neon](https://neon.tech) because the free tier is enough
and there's no credit card.

1. Create a project on Neon and copy the connection string.
2. `cp .env.example .env` and set `DB_URL` to that string (keep
   `?sslmode=require` on the end).
3. `pip install "psycopg[binary]"`
4. `python run_pipeline.py`, same command, now writing to the cloud.

## Tests

```powershell
pytest
```

The tests cover the transform rules one at a time (whitespace, date parsing,
missing values, dedupe, revenue). They use tiny handmade inputs so it's obvious
what each one is checking.

## Layout

```
sales_etl/
  config.py      paths, the DB url, logging setup
  extract.py     read the CSV
  transform.py   the cleaning rules, each a small function
  load.py        write to the database (idempotent)
  pipeline.py    glue + a short summary report
generate_data.py make the messy sample file
run_pipeline.py  entry point
tests/           pytest tests for the transform
sql/             example queries
```

## Notes to self / things I'd add next

- swap the full replace for an upsert once the table is big enough that
  rebuilding it every run gets slow
- write the clean data out as Parquet too, partitioned by date
- schedule it with GitHub Actions (there's a workflow in the `hosting/` folder
  one level up)
