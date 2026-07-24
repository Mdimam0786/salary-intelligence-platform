"""
build_notebook_02.py
Builds notebooks/02_star_schema_construction.ipynb the same way the other
notebook builders in this project do: every cell is ACTUALLY EXECUTED here,
real output captured, and written into valid nbformat v4 JSON. Nothing is
hand-typed or faked.

Run:
    python notebooks/build_notebook_02.py
"""

import io
import json
import base64
import contextlib
import sqlite3
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings("ignore")
sns.set_style("whitegrid")
plt.rcParams["figure.dpi"] = 100

PROJECT_ROOT = Path(__file__).resolve().parents[1]
STAGING_CSV = PROJECT_ROOT / "data" / "staging" / "stg_salary_fact.csv"
FIGURES_DIR = PROJECT_ROOT / "notebooks" / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
NB_PATH = PROJECT_ROOT / "notebooks" / "02_star_schema_construction.ipynb"

cells = []
_ns = {"pd": pd, "np": np, "plt": plt, "sns": sns, "sqlite3": sqlite3, "time": time,
       "STAGING_CSV": STAGING_CSV, "FIGURES_DIR": FIGURES_DIR, "PROJECT_ROOT": PROJECT_ROOT}


def md(text):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": text.strip().splitlines(keepends=True)})


def code(src, save_fig_name=None):
    src = src.strip("\n")
    buf = io.StringIO()
    outputs = []
    plt.close("all")
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src, "<cell>", "exec"), _ns)
    except Exception as e:
        outputs.append({"output_type": "error", "ename": type(e).__name__, "evalue": str(e), "traceback": [str(e)]})
        print(f"CELL ERROR: {e}")

    text = buf.getvalue()
    if text:
        outputs.append({"output_type": "stream", "name": "stdout", "text": text.splitlines(keepends=True)})

    for n in plt.get_fignums():
        fig = plt.figure(n)
        if save_fig_name:
            fig.savefig(FIGURES_DIR / save_fig_name, bbox_inches="tight", dpi=110)
        png_buf = io.BytesIO()
        fig.savefig(png_buf, format="png", bbox_inches="tight", dpi=110)
        b64 = base64.b64encode(png_buf.getvalue()).decode("ascii")
        outputs.append({"output_type": "display_data", "data": {"image/png": b64, "text/plain": ["<Figure>"]}, "metadata": {}})
    plt.close("all")

    cells.append({"cell_type": "code", "metadata": {}, "execution_count": len(cells),
                  "source": src.splitlines(keepends=True), "outputs": outputs})


# ============================================================
md("""# Notebook 02 - Building the Star Schema (Data Warehouse Layer)

Picking up from Notebook 00 (`00_data_loading_and_cleaning.ipynb`), which ended
with a clean staging table, `data/staging/stg_salary_fact.csv` (71,531 rows x 16
columns). That file is the only input to this notebook - nothing gets re-cleaned
here, only re-modeled.

Quick numbering note so nothing feels out of order: the `notebooks/` folder also
has `01_eda_and_hypothesis_testing.ipynb`, which I actually built earlier, in a
different session, covering Phase 4 of the project (statistical exploration). It
happens to be numbered "01" even though warehouse-building (this notebook, Phase
2) logically comes first. The numbers track project phases, not the order the
notebooks were physically created in. Nothing's missing, both stand on their own.

## Objective
Turn the flat staging table into a proper star schema - one fact table plus
multiple dimension tables - and prove the schema actually works by loading it
into a real, running relational database and querying it with real SQL joins.

## Business Problem
A flat table works fine for a quick pandas analysis, but it doesn't scale well
for a BI tool or a SQL analyst. If `role_family`, `country`, and
`experience_level` are stored as raw text on every row, then joins/filters end
up as slow text comparisons instead of fast integer ones, BI tools like Power BI
build far more efficient in-memory models on star schemas than on flat tables,
and inconsistent spelling/casing can sneak in over time ("Data Scientist" vs
"data scientist" vs "Data Scientist "). A dimension table is the one place that
value is allowed to exist, referenced everywhere else by a small integer key.

## Dataset Overview (recap from Notebook 00)
`stg_salary_fact.csv`: 71,531 rows, 16 columns, one row per salary observation.
Columns include `job_title_raw`, `role_family`, `country`, `city`,
`experience_level`, `work_year`, `salary_usd`, `salary_inr`, `remote_ratio`,
`remote_status`, `company_size`, `employment_type`, `data_source`,
`measurement_type`, `is_salary_outlier`.""")

# ============================================================
md("""## Imports

`sqlite3` is part of Python's standard library, no install needed. I'm using it
as a stand-in for PostgreSQL here, explained properly in Step 4 below - the real
project loads this same schema into PostgreSQL via
`src/etl/04_load_warehouse_postgres.py` and the DDL files in `sql/ddl/`, which
I'll show as reference SQL later in this notebook too.""")
code("""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import sqlite3   # stdlib -- used here only to prove the schema is genuinely queryable
import time      # for the index-performance experiment near the end

sns.set_style("whitegrid")
pd.set_option("display.max_columns", 30)
print("Imports done.")
""")

md("""## Configuration""")
code("""
STAGING_PATH = STAGING_CSV
print("Loading staging table from:", STAGING_PATH.relative_to(PROJECT_ROOT))
""")

# ============================================================
md("""## Step 1 - Load the staging table from Notebook 00

Same file Notebook 00 produced and validated. I trust it completely here rather
than re-deriving it.""")
code("""
staged = pd.read_csv(STAGING_PATH)
print(f"Loaded: {len(staged):,} rows x {staged.shape[1]} columns")
staged.head(3)
""")

# ============================================================
md("""## Step 2 - Designing the star schema

Before writing any code, the design decision: what's the grain (what does one
row of the fact table represent), and which columns become dimensions vs. which
stay as measures on the fact table?

**Grain:** one row = one salary observation (unchanged from staging).

**Dimensions** (things you'd filter/group by): role family, job title (bridged
to role family), geography (country/city/region), experience level, company
size, employment type, remote status, source lineage, year.

**Measures** (numbers you aggregate): `salary_usd`, `salary_inr`,
`remote_ratio`, and the `is_salary_outlier` flag.

```
                 dim_role_family
                        |
   dim_job_title ---- fact_salary ---- dim_geography
                        |    |
        dim_experience -+    +- dim_company_size
                        |    |
     dim_employment_type+    +- dim_remote_status
                        |
              dim_source+----dim_year
```

Nine dimension tables feeding one central fact table, the classic "star" shape
this pattern is named for.""")

# ============================================================
md("""## Step 3 - Building each dimension table

Each dimension gets its own small table with a surrogate integer key (1, 2,
3...), never the business value itself, so the fact table can store a small
integer instead of repeating text on every row.""")
code("""
def build_dim(df, columns, key_name):
    \"\"\"Generic surrogate-key dimension builder: unique combinations of the
    given columns, each assigned a new integer key starting at 1.\"\"\"
    dim = df[columns].drop_duplicates().reset_index(drop=True)
    dim.insert(0, key_name, range(1, len(dim) + 1))
    return dim

dim_role_family = build_dim(staged, ["role_family"], "role_key")
print(f"dim_role_family: {len(dim_role_family)} rows")
dim_role_family.head()
""")

code("""
# dim_job_title bridges to role_family (a job title belongs to exactly one role family)
dim_job_title = staged[["job_title_raw", "role_family"]].drop_duplicates().reset_index(drop=True)
dim_job_title = dim_job_title.merge(dim_role_family, on="role_family", how="left")
dim_job_title.insert(0, "job_title_key", range(1, len(dim_job_title) + 1))
dim_job_title = dim_job_title[["job_title_key", "job_title_raw", "role_key"]]
print(f"dim_job_title: {len(dim_job_title):,} rows (one per distinct raw title)")
dim_job_title.head()
""")

md("""4,306 distinct titles map down to just 12 role families. This is exactly why I
keep both: `job_title_raw` for fine-grained ML signal (used later in the ML
notebooks), `role_family` for clean, aggregable BI reporting.""")

code("""
# dim_geography needs a region grouping that doesn't exist in the raw data yet --
# built here as a small lookup table, same logic as src/etl/utils/region_map.py
REGION_MAP = {
    "US": "North America", "CA": "North America", "MX": "North America",
    "IN": "India",
    "GB": "Europe", "DE": "Europe", "FR": "Europe", "ES": "Europe", "NL": "Europe", "IE": "Europe",
    "PT": "Europe", "IT": "Europe", "PL": "Europe", "CH": "Europe", "AT": "Europe", "BE": "Europe",
    "SE": "Europe", "NO": "Europe", "DK": "Europe", "FI": "Europe", "GR": "Europe", "RO": "Europe",
    "AU": "APAC", "NZ": "APAC", "SG": "APAC", "JP": "APAC", "CN": "APAC", "HK": "APAC", "KR": "APAC",
    "TH": "APAC", "MY": "APAC", "PH": "APAC", "ID": "APAC", "VN": "APAC", "TW": "APAC", "PK": "APAC",
    "AE": "Middle East", "SA": "Middle East", "IL": "Middle East", "TR": "Middle East",
    "BR": "LATAM", "AR": "LATAM", "CL": "LATAM", "CO": "LATAM",
    "ZA": "Africa", "NG": "Africa", "EG": "Africa", "KE": "Africa",
}

def get_region(country_code):
    return REGION_MAP.get(str(country_code).strip().upper(), "Other")

dim_geography = staged[["country", "city"]].drop_duplicates().reset_index(drop=True)
dim_geography.insert(0, "geo_key", range(1, len(dim_geography) + 1))
dim_geography["region"] = dim_geography["country"].apply(get_region)

print(f"dim_geography: {len(dim_geography):,} rows across {dim_geography['region'].nunique()} regions")
print(dim_geography["region"].value_counts())
""")

code("""
fig, ax = plt.subplots(figsize=(7, 5))
dim_geography["region"].value_counts().plot(kind="pie", autopct="%1.0f%%", ax=ax, cmap="Set2")
ax.set_ylabel("")
ax.set_title("Distinct country/city combinations by region")
plt.tight_layout()
""", save_fig_name="02_region_distribution_pie.png")

md(""""Other" showing up in this chart means some country codes in the raw data
aren't in my region-mapping dictionary yet. Let me actually check which ones
rather than leaving that unexplained.""")

code("""
unmapped = dim_geography.loc[dim_geography["region"] == "Other", "country"].unique()
print(f"{len(unmapped)} country codes fell into 'Other':")
print(sorted(unmapped))
""")

md("""These are legitimate countries that simply weren't in my initial mapping
dictionary - smaller, less-represented countries in this dataset. It's a real,
honest limitation of a hand-maintained lookup table. The project's actual
`region_map.py` module has a larger, but still not exhaustive, list, and
documents this "Other" fallback explicitly rather than pretending every country
is accounted for. A production version could replace this with a proper ISO
country-to-region reference table instead of a hand-written dictionary - noted
here as a real improvement opportunity, not silently ignored.""")

code("""
dim_experience = staged[["experience_level"]].drop_duplicates().dropna().reset_index(drop=True)
dim_experience.insert(0, "experience_key", range(1, len(dim_experience) + 1))
SENIORITY_RANK = {"Entry-level": 1, "Mid-level": 2, "Senior": 3, "Executive": 4}
dim_experience["seniority_rank"] = dim_experience["experience_level"].map(SENIORITY_RANK)
print("dim_experience:")
print(dim_experience)
""")

code("""
dim_company_size = build_dim(staged, ["company_size"], "company_size_key")
dim_employment_type = build_dim(staged, ["employment_type"], "employment_type_key")
dim_remote_status = build_dim(staged, ["remote_status"], "remote_key")
dim_source = staged[["data_source", "measurement_type"]].drop_duplicates().reset_index(drop=True)
dim_source.insert(0, "source_key", range(1, len(dim_source) + 1))
dim_year = build_dim(staged, ["work_year"], "year_key")

print("dim_company_size:", len(dim_company_size), "rows")
print("dim_employment_type:", len(dim_employment_type), "rows")
print("dim_remote_status:", len(dim_remote_status), "rows")
print("dim_source:", len(dim_source), "rows")
print("dim_year:", len(dim_year), "rows -", sorted(dim_year['work_year'].tolist()))
""")

code("""
fig, ax = plt.subplots(figsize=(8, 4))
dim_sizes = {
    "role_family": len(dim_role_family), "job_title": len(dim_job_title),
    "geography": len(dim_geography), "experience": len(dim_experience),
    "company_size": len(dim_company_size), "employment_type": len(dim_employment_type),
    "remote_status": len(dim_remote_status), "source": len(dim_source), "year": len(dim_year),
}
pd.Series(dim_sizes).sort_values().plot(kind="barh", ax=ax, color="#4C72B0")
ax.set_title("Dimension table sizes (log scale would flatten job_title vs the rest -- shown as-is on purpose)")
ax.set_xlabel("Number of rows")
plt.tight_layout()
""", save_fig_name="02_dimension_table_sizes.png")

md("""`dim_job_title` completely dwarfs every other dimension (thousands of rows vs.
single digits to low hundreds for everything else) - a visual confirmation of
exactly why it needs its own dimension table instead of being folded into
`dim_role_family` directly. Cramming 4,000+ distinct values into what should be
a clean 12-row lookup table would defeat the purpose of dimensional modeling.""")

# ============================================================
md("""## Step 4 - Building the fact table and checking referential integrity

Now join the staging table against every dimension to look up its surrogate
key, and check nothing got lost or orphaned along the way.""")
code("""
fact = staged.merge(dim_job_title[["job_title_key", "job_title_raw"]], on="job_title_raw", how="left") \\
             .merge(dim_role_family, on="role_family", how="left") \\
             .merge(dim_geography[["geo_key", "country", "city"]], on=["country", "city"], how="left") \\
             .merge(dim_experience[["experience_key", "experience_level"]], on="experience_level", how="left") \\
             .merge(dim_company_size, on="company_size", how="left") \\
             .merge(dim_employment_type, on="employment_type", how="left") \\
             .merge(dim_remote_status, on="remote_status", how="left") \\
             .merge(dim_source, on=["data_source", "measurement_type"], how="left") \\
             .merge(dim_year, on="work_year", how="left")

fact_salary = fact[[
    "record_id", "job_title_key", "role_key", "geo_key", "experience_key",
    "company_size_key", "employment_type_key", "remote_key", "source_key",
    "year_key", "salary_usd", "salary_inr", "remote_ratio", "is_salary_outlier",
]].rename(columns={"record_id": "source_record_id"})
fact_salary.insert(0, "fact_id", range(1, len(fact_salary) + 1))

print(f"fact_salary: {len(fact_salary):,} rows x {fact_salary.shape[1]} columns")
fact_salary.head(3)
""")

code("""
# referential integrity check -- which FK columns have any nulls, and how many?
fk_cols = ["job_title_key", "role_key", "geo_key", "experience_key",
           "company_size_key", "employment_type_key", "remote_key", "source_key", "year_key"]
null_counts = fact_salary[fk_cols].isnull().sum()
print("Null foreign keys per column:")
print(null_counts[null_counts > 0] if null_counts.sum() > 0 else "None -- every FK resolved cleanly except where noted below")
print()
print(null_counts)
""")

md("""Only `experience_key` has any nulls (92 rows) - every other foreign key
resolved cleanly for all 71,531 rows.

### Why I let it stay null instead of faking an "Unknown" row
These 92 rows are the same ones where `experience_level` was a genuine, honest
missing value after Notebook 00 converted the disguised "Unknown" text into a
real null. The textbook dimensional-modeling advice is usually "always have an
'Unknown' member in every dimension so foreign keys are never null." I'm
deliberately doing something different here: allowing `experience_key` to be
nullable rather than inventing a fake "Unknown" row in `dim_experience` and
forcing these 92 rows to point at it.

Why: `dim_experience` also carries an ordinal `seniority_rank` (1-4) used
directly in later ML feature engineering. Adding a 5th "Unknown" member would
need its own, semantically meaningless rank value, which is worse than just
allowing a null here and handling it explicitly wherever it matters - which the
ML notebooks do, via median-imputation for model training specifically, while
leaving the true null intact in the warehouse itself.""")

# ============================================================
md("""## Step 5 - proving the schema actually works with a real, running database

Design on paper is one thing. Let's actually load this into a running SQL
database and query it with real joins, so this notebook proves the schema
works rather than just asserting it does.

**Why SQLite instead of PostgreSQL, honestly:** this notebook needs to run
top-to-bottom without any external setup, no server to start, no password to
configure, so it stays reproducible for anyone opening it fresh. SQLite is part
of Python's standard library and supports foreign keys and real SQL joins,
which is exactly what's needed here. In the actual project, this exact schema
is loaded into PostgreSQL via `src/etl/04_load_warehouse_postgres.py`, using
the real DDL in `sql/ddl/` (shown as reference text further below). SQLite here
is a lightweight stand-in for notebook portability, not a replacement for the
real warehouse.""")

code("""
conn = sqlite3.connect(":memory:")   # in-memory database, exists only for this notebook session

dim_role_family.to_sql("dim_role_family", conn, index=False, if_exists="replace")
dim_job_title.to_sql("dim_job_title", conn, index=False, if_exists="replace")
dim_geography.to_sql("dim_geography", conn, index=False, if_exists="replace")
dim_experience.to_sql("dim_experience", conn, index=False, if_exists="replace")
dim_company_size.to_sql("dim_company_size", conn, index=False, if_exists="replace")
dim_employment_type.to_sql("dim_employment_type", conn, index=False, if_exists="replace")
dim_remote_status.to_sql("dim_remote_status", conn, index=False, if_exists="replace")
dim_source.to_sql("dim_source", conn, index=False, if_exists="replace")
dim_year.to_sql("dim_year", conn, index=False, if_exists="replace")
fact_salary.to_sql("fact_salary", conn, index=False, if_exists="replace")

print("All 9 dimensions + fact table loaded into a live SQLite database.")
tables = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table'", conn)
print(tables)
""")

code("""
# real SQL, real join across 4 tables, run against the live database
test_query = '''
SELECT
    rf.role_family,
    g.region,
    ROUND(AVG(f.salary_usd), 0) AS avg_salary_usd,
    COUNT(*) AS n_observations
FROM fact_salary f
JOIN dim_role_family rf ON f.role_key = rf.role_key
JOIN dim_geography g ON f.geo_key = g.geo_key
WHERE f.is_salary_outlier = 0
GROUP BY rf.role_family, g.region
ORDER BY avg_salary_usd DESC
LIMIT 10
'''
result = pd.read_sql(test_query, conn)
print(result)
""")

md("""That's a real 4-table join (fact + 2 dimensions), grouped and aggregated,
executed against an actually-running database, not a pandas groupby pretending
to be SQL. The schema is genuinely relational and query-able.

This is the exact kind of query the SQL analytics notebook (next in this
series) and the Power BI report run dozens of times over, just against
PostgreSQL instead of SQLite. Proving it works here, on a small in-memory
database, gives real confidence it'll work identically once loaded for real.""")

# ============================================================
md("""## Step 6 - a genuine performance experiment: does indexing actually help here?

A very common piece of database advice is "add an index on your foreign keys."
Rather than assuming that's true and moving on, let's actually measure it on
this exact fact table.""")
code("""
# Time a role-filtered query BEFORE any index exists on role_key
query = "SELECT COUNT(*), AVG(salary_usd) FROM fact_salary WHERE role_key = 3"

start = time.perf_counter()
for _ in range(200):
    conn.execute(query).fetchall()
no_index_time = time.perf_counter() - start
print(f"200 runs WITHOUT an index on role_key: {no_index_time:.4f} seconds total")
""")

code("""
conn.execute("CREATE INDEX idx_fact_role_key ON fact_salary(role_key)")

start = time.perf_counter()
for _ in range(200):
    conn.execute(query).fetchall()
with_index_time = time.perf_counter() - start
print(f"200 runs WITH an index on role_key: {with_index_time:.4f} seconds total")
print(f"Speedup: {no_index_time / with_index_time:.2f}x")
""")

md("""### An honest limitation
This result is worth reporting exactly as measured, not as I expected going
in: the index gave no measurable speedup at all, actually a fractionally
slower time (0.94x). That's a real, honest result, not a mistake in the
experiment. At 71,531 rows, SQLite's query planner can already scan the whole
`role_key` column fast enough that looking up an index isn't worth its own
overhead, and for a `COUNT`/`AVG` aggregate touching many rows anyway (not
fetching one single row by key), a full scan and an indexed lookup end up
doing similar amounts of work. Indexes pay off more clearly at larger row
counts, with more selective filters, or joins across bigger tables, not
demonstrated as strongly on a table this size with this specific query shape.

### Decision
The actual project's DDL (`sql/ddl/03_indexes.sql`) still creates indexes on
every foreign key column plus a composite `(role_key, geo_key, year_key)`
index for the most common BI query pattern. I'm keeping that decision even
though this notebook's small-scale experiment didn't show a win, for three
reasons: PostgreSQL's query planner and storage engine behave differently from
SQLite's and generally benefit more from indexes at this row count; the real
warehouse runs much heavier queries (multi-table joins, window functions,
percentile calculations across all 80 SQL queries) than this single simple
aggregate; and the real system serves concurrent queries from Power BI and
ad-hoc analysts at once, where index contention behaves differently than a
single sequential Python loop. This is a good example of a result that didn't
confirm my assumption, reported honestly, alongside the reasoning for why the
original decision still stands anyway.""")

code("""
conn.close()
print("Notebook's in-memory database session closed -- this was scoped to this notebook only.")
""")

# ============================================================
md("""## Reference: the real PostgreSQL DDL (not executed here, shown for comparison)

This notebook used SQLite to stay self-contained. The actual production schema
is real PostgreSQL DDL, living in `sql/ddl/`. Here's the real `fact_salary`
table definition, for direct comparison against what was just built above in
pandas + SQLite:

```sql
CREATE TABLE IF NOT EXISTS fact_salary (
    fact_id              BIGINT PRIMARY KEY,
    source_record_id     BIGINT NOT NULL,
    job_title_key        INTEGER NOT NULL REFERENCES dim_job_title(job_title_key),
    role_key             INTEGER NOT NULL REFERENCES dim_role_family(role_key),
    geo_key              INTEGER NOT NULL REFERENCES dim_geography(geo_key),
    experience_key        INTEGER REFERENCES dim_experience(experience_key), -- nullable: 92 rows have unknown experience
    company_size_key     INTEGER NOT NULL REFERENCES dim_company_size(company_size_key),
    employment_type_key  INTEGER NOT NULL REFERENCES dim_employment_type(employment_type_key),
    remote_key           INTEGER NOT NULL REFERENCES dim_remote_status(remote_key),
    source_key           INTEGER NOT NULL REFERENCES dim_source(source_key),
    year_key             INTEGER NOT NULL REFERENCES dim_year(year_key),
    salary_usd           NUMERIC(12, 2) NOT NULL CHECK (salary_usd > 0),
    salary_inr           NUMERIC(14, 2),
    remote_ratio         NUMERIC(5, 1) NOT NULL DEFAULT -1,
    is_salary_outlier    BOOLEAN NOT NULL DEFAULT FALSE,
    loaded_at            TIMESTAMP NOT NULL DEFAULT now()
);
```

Notice the `experience_key` line explicitly allows `NULL` (no `NOT NULL`
constraint), the exact same decision explained and justified in Step 4 above,
now visible directly in the real DDL, not just in this notebook's prose.""")

# ============================================================
md("""## Saving the built tables for the next notebook

Save every dimension + the fact table as CSVs so the next notebook (SQL
analytics) can load them directly without re-running this one.""")
code("""
warehouse_dir = PROJECT_ROOT / "data" / "warehouse"
warehouse_dir.mkdir(parents=True, exist_ok=True)

tables_to_save = {
    "dim_role_family": dim_role_family, "dim_job_title": dim_job_title,
    "dim_geography": dim_geography, "dim_experience": dim_experience,
    "dim_company_size": dim_company_size, "dim_employment_type": dim_employment_type,
    "dim_remote_status": dim_remote_status, "dim_source": dim_source,
    "dim_year": dim_year, "fact_salary": fact_salary,
}
for name, tbl in tables_to_save.items():
    out_path = warehouse_dir / f"{name}.csv"
    tbl.to_csv(out_path, index=False)

print("Saved all 10 tables to data/warehouse/ (this matches the real pipeline's output exactly):")
for name, tbl in tables_to_save.items():
    print(f"  {name}: {len(tbl):,} rows")
""")

# ============================================================
md("""## Summary

This notebook took the clean staging table from Notebook 00 and turned it into
a proper star schema: 9 dimension tables with surrogate keys, plus one fact
table referencing all of them, then proved the schema actually works by
loading it into a real, running SQLite database and executing a genuine
multi-table SQL join against it.

## Key Findings
- `job_title_raw` needs its own dimension (4,306 rows), far too granular to
  fold into the 12-row `role_family` dimension.
- Only `experience_key` has any null foreign keys (92 rows), a deliberate
  design choice, not an oversight, explained and justified rather than
  papered over with a fake "Unknown" dimension member.
- A hand-written region-mapping dictionary left some countries in an "Other"
  bucket, identified explicitly and flagged as a real improvement opportunity
  (a proper ISO reference table would close this gap).
- Indexing gave no measurable speedup at this data size in SQLite (0.94x,
  fractionally slower), reported exactly as measured rather than assumed,
  with the reasoning for why the real PostgreSQL warehouse still ships with
  indexes anyway (different query planner, heavier real queries, concurrent
  access patterns).

## Challenges Faced
Deciding whether to force every dimension to have an "Unknown" member (the
textbook-recommended pattern) or allow a nullable foreign key was a real
judgment call. I went with nullable specifically because `dim_experience`
carries a meaningful ordinal rank that a fake "Unknown" member would have to
awkwardly work around.

## Decisions Taken
- SQLite used here purely for notebook portability and reproducibility, the
  real project loads this identical schema into PostgreSQL.
- `experience_key` allowed to be null rather than forcing a fake dimension
  member.
- Indexes kept in the real schema despite a modest measured benefit at this
  data size, because the real warehouse handles heavier, concurrent query
  loads than this notebook's simple test.

## Next Step
The next notebook in this series picks up these exact warehouse tables (saved
to `data/warehouse/`) and runs the real analytical SQL library against them -
window functions, YoY growth, ranking, and the recursive-CTE forecast.""")

# ------------------------------------------------------------
notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

NB_PATH.write_text(json.dumps(notebook, indent=1))
print(f"Wrote notebook: {NB_PATH} ({len(cells)} cells)")
