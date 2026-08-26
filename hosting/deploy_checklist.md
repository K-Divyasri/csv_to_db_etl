# Pre-push checklist

Run through this before the first `git push` and again before you share the repo link.
Most of these are five-second checks that save you from leaking a password or pushing a repo
that won't run on anyone else's machine.

## Secrets

- [ ] No connection strings, passwords, or API keys typed directly in any `.py` file. Search
      the project for `postgresql://` and `password` to be sure.
- [ ] `.env` exists locally and holds `DB_URL`, but is listed in `.gitignore`.
- [ ] `git status` does not show `.env` as tracked or staged. If it does, stop and fix it.
- [ ] A `.env.example` with placeholder values IS committed, so others know what to set.
- [ ] In CI, `DB_URL` is set as a GitHub repository Secret, not pasted into the YAML.

## .gitignore

- [ ] Covers `.env`, `*.db`, `data/*.db`, `__pycache__/`, `.venv/`, `*.pyc`.
- [ ] You are not accidentally committing the SQLite file or the raw data dump if it's large.

## requirements.txt

- [ ] Lists every package the pipeline imports: pandas, sqlalchemy, python-dotenv.
- [ ] Includes the Postgres driver (`psycopg[binary]` or `psycopg2-binary`). This is the
      single most common reason a pipeline runs locally but dies in GitHub Actions.
- [ ] No editor/test-only junk that the runner doesn't need (optional, but cleaner).

## README

- [ ] Present at the repo root.
- [ ] Says what the project does in one or two sentences.
- [ ] Shows the one command to run it locally and notes that config comes from `DB_URL`.
- [ ] Mentions it's idempotent and scheduled via GitHub Actions.

## It actually works

- [ ] Pipeline runs end to end locally with no errors: `python run_pipeline.py`
      (or `python -m sales_etl` — whichever your build uses).
- [ ] You verified rows landed: `select count(*) from sales_clean` returns a sensible number.
- [ ] You ran it a SECOND time and the row count did not change (idempotent re-run confirmed).
- [ ] You tested the Neon connection on its own before blaming the pipeline.

## Repo hygiene

- [ ] Repo name is clear and lowercase-hyphenated, e.g. `sales-etl-pipeline`.
- [ ] Commit messages say what changed ("Add scheduled ETL workflow"), not "stuff" or "fix".
- [ ] The workflow file is at `.github/workflows/etl.yml`, not left in `hosting/`.
- [ ] You did a manual `workflow_dispatch` run in the Actions tab and it came back green.
