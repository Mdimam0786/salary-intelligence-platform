# How to Run This Project (VS Code)

This walks through running the whole thing locally in VS Code - Python
environment, PostgreSQL, the ETL pipeline, the notebooks, and the Streamlit
app. Follow it top to bottom the first time; after that you'll only need
the "Day-to-day" section at the bottom.

---

## 0. What you need installed first

- **Python 3.10+** - check with `python --version` in a terminal
- **PostgreSQL 14+** - this is the one piece most people don't already have,
  see Section 2 below
- **VS Code** with these two extensions (search in the Extensions panel,
  `Ctrl+Shift+X` / `Cmd+Shift+X`):
  - **Python** (by Microsoft)
  - **Jupyter** (by Microsoft) - needed to open the `.ipynb` files
  - Optional but useful: **SQLTools** + **SQLTools PostgreSQL Driver**, so
    you can browse the database and run `.sql` files straight from VS Code
    instead of a separate GUI tool

---

## 1. Open the project and set up the Python environment

```bash
cd salary-intelligence-platform
code .
```

Then open a terminal **inside VS Code** (`` Ctrl+` ``) and run:

```bash
python -m venv .venv

# activate it:
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows (cmd or PowerShell)

pip install -r requirements.txt
```

**Point VS Code at this environment:** press `Ctrl+Shift+P` /
`Cmd+Shift+P` → type "Python: Select Interpreter" → pick the one that says
`.venv` (it'll show the path ending in `.venv/bin/python` or
`.venv\Scripts\python.exe`). Do this once so the editor, the terminal, and
the notebooks all use the same environment.

If `pip install` fails specifically on `psycopg2-binary`, see
Troubleshooting at the bottom.

---

## 2. Install and set up PostgreSQL

### Install it

- **Windows**: download the installer from
  https://www.postgresql.org/download/windows/ and run it. During setup
  it'll ask you to set a password for the `postgres` superuser - remember
  it, you'll need it below. Leave the port as the default `5432`.
- **macOS**: easiest is Homebrew -
  ```bash
  brew install postgresql@16
  brew services start postgresql@16
  ```
- **Linux (Debian/Ubuntu)**:
  ```bash
  sudo apt update
  sudo apt install postgresql postgresql-contrib
  sudo service postgresql start
  ```

### Verify it's running

```bash
psql --version
```

If that command isn't found on Windows, it usually means PostgreSQL's `bin`
folder wasn't added to PATH during install - you can either re-run the
installer and check that option, or just use **pgAdmin** (installed
alongside PostgreSQL on Windows) as a GUI instead of the `psql` commands
below.

### Create the database

```bash
createdb salary_dw
```

On Windows, if `createdb` isn't recognized, open **pgAdmin**, connect to
your local server, right-click **Databases** → **Create** → **Database**,
name it `salary_dw`.

### Set up your credentials file

```bash
cp .env.example .env
```

Open `.env` in VS Code and fill in the password you set during PostgreSQL
install:

```
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/salary_dw
```

Then load it into your terminal session:

```bash
export $(cat .env | xargs)          # macOS / Linux

# Windows PowerShell - set it manually instead:
$env:DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/salary_dw"
```

`.env` is already in `.gitignore` - it will not get committed to GitHub.

---

## 3. Run the pipeline, in order

Each step depends on the one before it, so run these in order the first
time. All commands run from the project root, with your `.venv` activated.

```bash
# 1. Load the two raw CSVs, profile them
python src/etl/01_ingest_raw.py

# 2. Clean, dedupe, reclassify roles, flag outliers -> staging table
python src/etl/02_clean_and_reconcile.py

# 3. Build the 9 dimension tables + fact table (in-memory / CSV)
python src/etl/03_build_dimensions.py

# 4. Load everything into PostgreSQL (needs .env loaded, DB running)
python src/etl/04_load_warehouse_postgres.py

# 5. Build the 40-column ML feature store
python src/etl/05_feature_engineering.py

# 6. Train the models
python ml/01_train_salary_regression.py
python ml/02_salary_classification.py
python ml/03_role_and_skill_recommendation.py "Data Scientist" "IN" "Senior"
python ml/04_employee_segmentation.py
python ml/05_anomaly_detection.py
python ml/06_model_explainability_shap.py   # optional, needs: pip install shap
python ml/07_inference_pipeline.py          # quick smoke test, not required

# 7. Generate the statistics report (used by the Streamlit Statistics tab)
python src/analysis/statistics_report.py
```

Each script logs to `logs/` and prints a summary as it runs - if one fails,
the error will tell you which step to look at; you don't need to re-run the
ones before it.

### Checking the warehouse loaded correctly

```bash
psql salary_dw -c "SELECT COUNT(*) FROM fact_salary;"
```

Should return `71531`. Or, if you installed the SQLTools extension, connect
to `salary_dw` from the SQLTools panel in VS Code's sidebar and browse the
tables directly.

### Running the analytical SQL library

The 125 queries in `sql/queries/*.sql` are meant to be run against this
warehouse - either via `psql salary_dw -f sql/queries/01_salary_distribution.sql`,
or opened directly in VS Code and run through the SQLTools extension.

---

## 4. Running the notebooks in VS Code

Open any notebook in `notebooks/` (e.g. `notebooks/00_data_loading_and_cleaning.ipynb`)
directly in VS Code - the Jupyter extension renders `.ipynb` files natively,
no separate Jupyter server needed.

- Every notebook already has real output baked in - you can read it top to
  bottom without running anything.
- If you want to re-run a notebook yourself: click **Select Kernel** in the
  top right, choose your `.venv` environment, then **Run All**. Note the
  notebooks read from `data/staging/` and `data/warehouse/`, so run the
  pipeline (Section 3) at least through the step that notebook depends on
  first.
- To rebuild a notebook from scratch with fresh output instead of running
  cell-by-cell, use its matching build script instead:
  ```bash
  python notebooks/build_notebook_00.py
  python notebooks/build_notebook.py       # notebook 01
  python notebooks/build_notebook_02.py
  python notebooks/build_notebook_03.py
  python notebooks/build_notebook_04.py
  python notebooks/build_notebook_05.py
  python notebooks/build_notebook_06.py
  ```

---

## 5. Running the Streamlit app locally

```bash
streamlit run streamlit_app/app.py
```

This opens the app in your browser at `http://localhost:8501`. It reads the
trained `.joblib` models from `ml/models/` and the feature store from
`data/features/`, so run the pipeline through Section 3 first (specifically
through the model training steps).

Stop it any time with `Ctrl+C` in the terminal it's running in.

---

## Day-to-day (after the first-time setup above)

Every time you come back to work on this:

```bash
cd salary-intelligence-platform
source .venv/bin/activate         # Windows: .venv\Scripts\activate
export $(cat .env | xargs)        # only needed if touching the DB (macOS/Linux)
```

Then open notebooks directly in VS Code, or re-run whichever `.py` script
you're working on. You only need to redo the full pipeline (Section 3) if
the raw data or an ETL script changed.

---

## Real bugs I found and fixed (not hypothetical - all hit live)

I actually stood up a real PostgreSQL 16 instance, loaded the full
71,531-row dataset, and ran the entire pipeline plus all 125 queries end
to end before calling this project done. That process caught five real
bugs that a read-through of the SQL never would have. Writing them down
here rather than quietly fixing and moving on, since a bug you actually
hit and fixed is worth more than a project with no bugs in its history.

**1. `ROUND(PERCENTILE_CONT(...), N)` fails with "function round(double
precision, integer) does not exist".** `PERCENTILE_CONT` always returns
`double precision` in Postgres, regardless of the input column's type, and
Postgres has no `ROUND(double precision, integer)` overload - only
`ROUND(numeric, integer)`. Every `PERCENTILE_CONT` call across the SQL
layer (73 instances across 13 files) needed an explicit `::numeric` cast
right after the `WITHIN GROUP (...)` clause. Fixed at the source in every
file, which correctly propagates the numeric type through any CTE that
uses the result downstream.

**2. `experience_key` loaded as `"1.0"` instead of `"1"`, breaking `COPY`
into an `INTEGER` column.** 92 rows have an unknown `experience_level`, so
that foreign key is nullable. Pandas silently upcasts a whole integer
column to `float64` the moment it contains even one `NaN`, and
`DataFrame.to_csv()` then writes `"1.0"` for every value, not just the
missing ones. Postgres's `COPY` does not do the implicit float-to-int cast
a normal `INSERT` would, so it rejected the file outright. Fixed by
casting the column to pandas' nullable `Int64` dtype before writing the
CSV, in `src/etl/03_build_dimensions.py`.

**3. `COPY` failed with "missing data for column loaded_at".**
`fact_salary` has a `loaded_at TIMESTAMP DEFAULT now()` column that's
populated at load time, not exported by the ETL. A plain
`COPY table FROM STDIN` with no explicit column list expects a value for
every table column, so it errored instead of applying the default. Fixed
by having the loader read the CSV's own header row and pass it as an
explicit column list to `COPY`, so Postgres correctly fills in the
default for the one column that isn't in the file.

**4. Stored procedure and both custom functions failed from any new
connection with "relation vw_salary_enriched does not exist".** The DDL
files each start with `SET search_path TO salary_dw;`, but that only
applies to the session that ran the DDL. A fresh `psql` session, Power BI,
or Streamlit's own database connection all default back to Postgres's
standard `public` search path and can't resolve an unqualified table name
inside a function body. Fixed properly, not worked around: `SET
search_path = salary_dw, public` is now pinned directly on each function
and procedure definition (the standard, documented Postgres fix for this
exact situation), and the loader also sets the default search_path at the
database level for convenience on future ad-hoc connections.

**5. A self-join query hung indefinitely instead of running in under a
second.** SQL query 72 (in
`sql/queries/07_career_progression_and_forecasting.sql`) joined
`vw_salary_enriched` to itself on `role_family <> role_family`, with a
comment claiming this was "12 role families = 144 rows, fine at this
scale." That comment was wrong - the join ran on the raw 70,092-row
table, not on 12 pre-aggregated rows, so Postgres had to build the full
cross product of every row in one role family against every row in
another *before* `GROUP BY` could reduce it. For the two largest role
families alone that's tens of millions of intermediate rows for a single
pair, across 132 ordered pairs. I caught this by watching `pg_stat_activity`
show two connections both still "active" on the same query after several
minutes - a real, live-caught fan-out bug, the same category as the
classic "join before aggregating" mistake. Fixed by aggregating each role
family down to one row in a CTE first, then self-joining the resulting
12-row table - the query now returns in about a second.

## Troubleshooting

**`pip install` fails on `psycopg2-binary`**
Usually a missing system PostgreSQL client library. On macOS:
`brew install postgresql` first, then retry pip install. On Linux:
`sudo apt install libpq-dev python3-dev` first. On Windows this is rare
since `psycopg2-binary` ships prebuilt wheels, but if it happens, make sure
you're on a 64-bit Python matching your OS architecture.

**`connection refused` when running `04_load_warehouse_postgres.py`**
PostgreSQL isn't running. macOS: `brew services start postgresql@16`.
Linux: `sudo service postgresql start`. Windows: check the "postgresql-x64-16"
service is running in Services (search "Services" in the Start menu).

**`password authentication failed for user "postgres"`**
The password in `.env` doesn't match what you set during install. You can
reset it:
```bash
psql -U postgres -c "ALTER USER postgres PASSWORD 'newpassword';"
```
then update `.env` to match.

**Notebook kernel shows the wrong Python / can't find pandas**
The notebook isn't using your `.venv`. Click **Select Kernel** (top right of
the notebook) and pick the interpreter matching your `.venv` path.

**`streamlit run` says a model file is missing**
The ML training scripts (Section 3, step 6) haven't been run yet, or were
run before the feature store existed. Run Section 3 in full order once.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
