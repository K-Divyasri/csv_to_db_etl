# Hosting this pipeline

You built an ETL: it reads a messy sales CSV, cleans it with pandas, and writes a table
called `sales_clean` into a database. Right now everything runs on your laptop and writes
to a SQLite file at `data/sales.db`. That's fine for learning. "Hosting" just means moving
the pieces off your laptop so the thing keeps working when your machine is asleep.

There are three pieces, and they get hosted in three different places:

1. The **code** lives on GitHub. That's just storage + version history for your files.
2. The **database** lives in the cloud, on Neon (free serverless Postgres). Instead of
   writing to a local SQLite file, the pipeline writes to a Postgres server on the internet.
3. The **runner** (the thing that actually executes `python run_pipeline.py` on a schedule)
   lives in GitHub Actions. It spins up a temporary Linux box once a day, runs your code,
   and shuts down.

All three are free at the size you're working at. You won't put in a credit card. The only
thing that changes in your code between "local" and "hosted" is one environment variable:
`DB_URL`. Same pipeline, different destination. That's the whole trick.

A note on the entry point before we start: this guide writes `python run_pipeline.py`, but
your build in `../build_from_scratch` might use `python -m sales_etl` instead. They do the
same thing. Open that folder, see which one actually runs, and use that command everywhere
below. Don't just paste mine and wonder why nothing happens.

---

## Step 1 — Put the code on GitHub

GitHub is where the code lives. First you make a local Git repo, then you make an empty repo
on the website, then you connect the two and push.

### 1a. Check Git knows who you are

Only needed once per machine. If you've committed before, skip it.

```powershell
git config --global user.name "Your Name"
git config --global user.email "mathuransada@gmail.com"
```

### 1b. The .gitignore — read this part, it's the one that bites people

Your repo must have a `.gitignore` file before your first commit. It's a plain text list of
things Git should pretend don't exist. The build folder already ships one; make sure it
contains at least these lines:

```
.env
*.db
data/*.db
__pycache__/
.venv/
venv/
*.pyc
```

The critical line is `.env`. That file holds your database password. If you commit it, it's
on the internet forever, even if you delete it in a later commit, because Git keeps history.
People scrape GitHub for leaked credentials within minutes. So: `.env` never gets committed,
ever. The project ships a `.env.example` instead, which has the variable names but fake
values, so other people know what to fill in. That one is safe to commit.

Quick sanity check before you go further:

```powershell
git status
```

If you see `.env` listed under "Untracked files", your `.gitignore` isn't catching it. Stop
and fix that before committing.

### 1c. Initialize, stage, commit

From inside the project folder you're going to push (the polished one, `build_from_scratch`):

```powershell
git init
git add .
git commit -m "Initial commit: CSV to Postgres ETL pipeline"
```

`git add .` stages everything that isn't ignored. The commit is a snapshot. After this, run
`git status` once more and confirm `.env` is nowhere in the output. If it shows up as staged,
you committed your secret — run `git rm --cached .env`, fix `.gitignore`, and commit again.

### 1d. Make the empty repo on github.com

In the browser:

1. Go to github.com, sign in (create the account first if you haven't).
2. Top-right, click the **+** then **New repository**.
3. Name it something like `sales-etl-pipeline`. Lowercase, hyphens, no spaces.
4. Leave it **Public** (fine for a portfolio) or Private, your call.
5. Do **not** check "Add a README", "Add .gitignore", or "Add a license". You want it
   completely empty, otherwise you'll get a conflict on your first push. Leave all boxes off.
6. Click **Create repository**.

GitHub then shows you a page with commands. Ignore most of it and use what's below — it's
the same thing.

### 1e. Connect and push

Copy the repo URL from that page (the `https://github.com/yourname/sales-etl-pipeline.git`
one). Then:

```powershell
git remote add origin https://github.com/YOURNAME/sales-etl-pipeline.git
git branch -M main
git push -u origin main
```

First push will pop a browser window or a credential prompt to log into GitHub. Do it. If it
asks for a password in the terminal, that won't work anymore — GitHub killed password auth.
Use the browser sign-in it offers, or a Personal Access Token as the password. The browser
flow is easier.

Refresh the GitHub page. Your files are there. The code is hosted. One piece down.

---

## Step 2 — Free cloud Postgres on Neon

Now the database. SQLite is a file; you can't easily point a cloud runner at a file on your
laptop. Postgres is a real server you connect to over the network, which is exactly what we
need. Neon gives you one for free.

### 2a. Sign up and create a project

1. Go to neon.tech and sign up (signing in with your GitHub account is the least friction).
2. It'll prompt you to create a project. Name it `sales-etl`. Pick the region closest to you.
3. Postgres version default is fine.
4. Click create. It provisions in a few seconds.

### 2b. Copy the connection string

After the project is created Neon shows a **Connection string** box. It looks like:

```
postgresql://alex:AbC123xyz@ep-cool-name-123456.us-east-2.aws.neon.tech/neondb?sslmode=require
```

That single string contains the username, password, host, and database name. Copy the whole
thing. There's usually a "Show password" / "pooled connection" toggle — the default pooled
string is fine for this.

Make sure it ends with `?sslmode=require`. Neon only accepts encrypted connections, so if
that's missing your connection will be refused. If for some reason it's not there, add it
yourself to the end of the string.

### 2c. Put it in .env

In your project folder, create (or edit) `.env`:

```
DB_URL=postgresql://alex:AbC123xyz@ep-cool-name-123456.us-east-2.aws.neon.tech/neondb?sslmode=require
```

No quotes, no spaces around the `=`. This file is gitignored, so it stays on your laptop.

How the code uses it: your pipeline reads `DB_URL` from the environment (via python-dotenv,
which loads `.env`) and hands it to SQLAlchemy's `create_engine(DB_URL)`. When the URL starts
with `sqlite:///` SQLAlchemy talks to a file; when it starts with `postgresql://` it talks to
Neon. Your pandas `df.to_sql("sales_clean", engine, if_exists="replace")` call doesn't change
at all. That's the payoff of using SQLAlchemy — the destination is just a string.

### 2d. Install the Postgres driver

SQLAlchemy needs a driver to actually speak Postgres. SQLite's is built into Python; Postgres
isn't. Install one:

```powershell
pip install "psycopg[binary]"
```

If you hit trouble with that on your setup, the older driver also works:

```powershell
pip install psycopg2-binary
```

With modern psycopg 3, the `postgresql://` URL works as-is. If you installed `psycopg2-binary`
instead and SQLAlchemy complains, change the URL prefix to `postgresql+psycopg2://`. Add
whichever one you used to `requirements.txt` so the cloud runner installs it too — this is a
very common reason the pipeline works locally but fails in GitHub Actions.

### 2e. Test the connection before running the whole pipeline

Don't run the full ETL just to find out the DB is unreachable. Test the connection in
isolation first:

```powershell
python -c "import os; from dotenv import load_dotenv; load_dotenv(); from sqlalchemy import create_engine, text; e=create_engine(os.environ['DB_URL']); print(e.connect().execute(text('select 1')).scalar())"
```

If it prints `1`, you're connected to Neon. If it throws, read the error: a timeout usually
means a wrong host or a firewall; an authentication error means a wrong password (re-copy the
string); an SSL error means `?sslmode=require` is missing.

---

## Step 3 — Run the pipeline against Neon

Nothing new to write. Because `DB_URL` now points at Neon, the same command loads to the cloud:

```powershell
python run_pipeline.py
```

(or `python -m sales_etl` — match your build). It'll churn through the CSV and write
`sales_clean` to Postgres instead of the local file.

### Verify the rows actually landed

Two ways. Quickest from the terminal:

```powershell
python -c "import os; from dotenv import load_dotenv; load_dotenv(); from sqlalchemy import create_engine, text; e=create_engine(os.environ['DB_URL']); print(e.connect().execute(text('select count(*) from sales_clean')).scalar())"
```

That prints the row count. Or use Neon's web UI: open your project, click **SQL Editor** in
the sidebar, and run:

```sql
select count(*) from sales_clean;
select * from sales_clean limit 10;
```

Seeing your cleaned rows in the browser, on a server you don't own, is the moment it clicks.

Run `python run_pipeline.py` a second time and check the count didn't double. Because the load
uses `if_exists="replace"`, a re-run drops and rebuilds the table — same row count every time.
That's idempotency, and it's why this pipeline is safe to run on a schedule.

---

## Step 4 — Automate it with GitHub Actions

Right now the pipeline only runs when you type the command. GitHub Actions runs it on a
schedule, on GitHub's machines, for free. You give it a YAML file describing the job and it
takes care of the rest.

### 4a. Put the workflow file in the right place

A workflow only runs if it lives at `.github/workflows/` in your repo. In this hosting folder
I've put a working example at `hosting/github_actions/etl.yml`. Copy it to the real location:

```powershell
mkdir .github\workflows
copy hosting\github_actions\etl.yml .github\workflows\etl.yml
```

(Adjust the source path to wherever this `hosting/` folder sits relative to your repo.) Open
it and check the run step matches your actual entry point — if your build uses
`python -m sales_etl`, change the line that says `python run_pipeline.py`. Then commit and push:

```powershell
git add .github\workflows\etl.yml
git commit -m "Add scheduled ETL workflow"
git push
```

### 4b. Give the runner the database URL — as a Secret

The workflow needs `DB_URL`, but your `.env` is gitignored and not on GitHub (correctly). So
you hand the URL to GitHub separately, as an encrypted Secret. The runner reads it at runtime
and it never appears in your code or logs.

1. On your repo page, go to **Settings**.
2. Left sidebar: **Secrets and variables** > **Actions**.
3. Click **New repository secret**.
4. Name it exactly `DB_URL` — the name has to match `${{ secrets.DB_URL }}` in the YAML,
   capitalization included.
5. Paste the full Neon connection string (the same one from your `.env`) into the value box.
6. Click **Add secret**.

That's it. The secret is write-only from here on — GitHub will never show you the value again,
only let you overwrite it. That's normal.

### 4c. Run it manually first, then trust the schedule

Don't wait a day to find out it's broken. The workflow has a manual trigger:

1. Repo page > **Actions** tab.
2. Pick the **ETL Pipeline** workflow on the left.
3. Click **Run workflow** > **Run workflow**.
4. A run appears; click into it, click the job, and watch the steps expand live.

Green check means it worked. Click any step to read its logs — you'll see pip installing, then
your pipeline's print output. If a step fails it goes red and the log shows the traceback. Read
it top to bottom; the real error is usually the last few lines.

After a successful manual run, the `schedule` block in the YAML takes over and runs it daily on
its own. Check back via the Actions tab anytime to see the history.

### 4d. The free-minutes thing, briefly

GitHub gives free accounts a couple thousand Actions minutes a month on private repos, and
unlimited on public repos. A run like this takes a minute or two, so a daily schedule uses
maybe 60 minutes a month — nowhere near the limit. Just know that if you ever set a cron to run
every minute, you'd burn through it. Daily or hourly is completely fine.

One quirk worth knowing: GitHub pauses scheduled workflows on repos that have had no activity
for ~60 days. If your demo goes quiet for two months and the schedule stops, a single push wakes
it back up.

---

## Troubleshooting

**`password authentication failed` / auth error from Neon.** The connection string is wrong or
stale. Re-copy it from the Neon dashboard — don't retype it by hand. If you reset the password
in Neon, update both your `.env` and the GitHub Secret.

**`SSL connection is required` / SSL error.** Your URL is missing `?sslmode=require` at the end.
Add it. Neon refuses unencrypted connections.

**`ModuleNotFoundError: No module named 'psycopg'` (or `pandas`, etc.), only in Actions.** The
package isn't in `requirements.txt`, so the runner never installed it. It works on your laptop
because you `pip install`ed it manually. Add every dependency to `requirements.txt`, push, re-run.

**`error: failed to push` / push rejected.** The remote has commits yours doesn't — usually
because you let GitHub add a README when creating the repo. Run `git pull origin main
--rebase`, resolve anything, then push again. Next time, create the repo empty.

**`Secret DB_URL not found` / the env var is empty in the run.** The secret name doesn't match.
It must be `DB_URL` in both the repo Settings and the `${{ secrets.DB_URL }}` reference in the
YAML. Check for typos and case.

**Connection times out from Actions but works locally.** Usually a transient Neon cold-start
(serverless databases sleep when idle and take a second to wake). Re-run the job. If it persists,
confirm the Secret holds the full string including the host.

**Pipeline runs, but `sales_clean` is empty or missing in Neon.** You probably ran against
SQLite by accident — `DB_URL` wasn't set in that shell, so the code fell back to the default.
Confirm `.env` exists and has `DB_URL`, or that the Secret is set for the Actions run.

---

## Putting it on your README and talking about it

When you write the project's README, describe it as what it is: an idempotent ETL pipeline that
ingests raw CSV sales data, cleans it with pandas, and loads it into Postgres, deployed to run
on a daily schedule via GitHub Actions against a serverless Neon database. Include the one
command to run it locally and a note that production config comes from `DB_URL`.

In an interview, the points that land:

- It's **idempotent** — `if_exists="replace"` means re-running never duplicates data, so a failed
  run is safe to just run again. Interviewers care a lot about this.
- **Config is environment-driven** — the exact same code runs against local SQLite and cloud
  Postgres by swapping one connection string. Nothing hardcoded.
- **Secrets are handled properly** — credentials live in `.env` locally and in GitHub Secrets in
  CI, never in the repo. You can say "I keep credentials out of source control" and mean it.
- **It's actually scheduled and observable** — it runs daily on its own and you can read the logs
  of any run. That's the difference between a script and a pipeline.

Have the Neon SQL editor open with a `select count(*)` ready. Showing live data beats describing it.
