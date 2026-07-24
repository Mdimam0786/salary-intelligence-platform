# SQL Guide

This is the guide to the SQL side of the project - `sql/ddl/` (the database
itself) and `sql/queries/` (125 business queries on top of it). If you want
the short version: load the DDL files in order, load the data, then run any
query file against `salary_dw`.

## 1. The database itself (`sql/ddl/`)

I built this as a star schema, not a flat table. Here's why that choice
matters and isn't just "because that's what they teach in courses":

- One **fact table** (`fact_salary`) holds one row per salary observation -
  just the numbers and foreign keys, nothing descriptive.
- Nine **dimension tables** (`dim_role`, `dim_country`, `dim_experience`,
  `dim_company_size`, `dim_employment_type`, `dim_remote_status`,
  `dim_date`, `dim_data_source`, `dim_measurement_type`) hold the
  descriptive text - country names, role titles, and so on.

The point of splitting it this way is repetition control. If "United
States" is stored as text on every single row, that's the same string
copied tens of thousands of times, and if you ever need to fix a typo in
that name you'd have to fix it everywhere. With a star schema, "United
States" lives once in `dim_country`, and every fact row just points to it
with a small integer key. This is also exactly the shape Power BI expects,
so the same warehouse feeds both the SQL layer and the BI layer without
duplicating any data.

Files, in load order:

| File | What it creates |
|---|---|
| `01_create_schema_and_dims.sql` | The schema itself, then all 9 dimension tables |
| `02_create_fact_table.sql` | `fact_salary`, with foreign keys into every dimension |
| `03_indexes.sql` | Indexes on the columns that get filtered/joined most |
| `04_views.sql` | `vw_salary_enriched` and two summary views (joins the fact table back to its dimensions so queries don't need 9-way joins every time) |
| `05_materialized_views.sql` | `mv_role_region_year_stats` - a pre-aggregated table refreshed on demand, for the heaviest dashboard queries |
| `06_functions_procedures_triggers.sql` | Two reusable functions, a refresh procedure, and an audit trigger |

`vw_salary_enriched` is the view almost every query in `sql/queries/`
actually selects from - it's the fact table already joined to every
dimension, with plain text columns (role_family, country, experience_level,
etc.) instead of foreign keys, so a query reads like a normal business
question instead of a maze of joins.

## 2. The 125 queries (`sql/queries/`)

Split into 11 files by business theme, so each file maps to one or more
Power BI pages instead of being one giant undifferentiated list:

| File | Theme | Count |
|---|---|---|
| `01_salary_distribution.sql` | Distribution shape, percentiles, outliers | 10 |
| `02_ranking_and_topn.sql` | Rankings, dynamic Top-N, quartiles | 10 |
| `03_trends_yoy_and_moving_average.sql` | Year-over-year growth, moving averages | 10 |
| `04_salary_premium_analysis.sql` | Remote/experience/company/title premiums | 12 |
| `05_geographic_intelligence.sql` | Region/country/city analysis, India deep-dive | 12 |
| `06_remote_work_intelligence.sql` | Remote adoption trends and pay effects | 8 |
| `07_career_progression_and_forecasting.sql` | Career ladders, a recursive-CTE forecast | 10 |
| `08_kpis_data_quality_and_persona_dashboards.sql` | Executive KPIs, data quality checks | 8 |
| `09_salary_bands_pivoting_cohorts.sql` | Salary bands, pivot tables, cohort tracking | 15 |
| `10_company_and_employment_intelligence.sql` | Company size and employment type pay gaps | 15 |
| `11_market_benchmarking_advanced.sql` | Benchmarking index, z-scores, IQR outliers, CI | 15 |

Full details and the "interview checklist" of every SQL technique used
(window functions, recursive CTEs, `FILTER`-based pivots, self-joins, and
so on) are in `sql/queries/README.md` - I kept that as the single source of
truth for the technique list instead of repeating it here, so it can't
drift out of sync.

## 3. Why I picked certain techniques over others

**Why `PERCENTILE_CONT` instead of `AVG` for "typical" salary** - average
gets pulled around by a small number of very high earners. Median (the
50th percentile) is a better "typical person" number, and Postgres doesn't
have a plain `MEDIAN()` function, so `PERCENTILE_CONT(0.5) WITHIN GROUP
(ORDER BY ...)` is the correct way to compute it.

**Why `FILTER (WHERE ...)` instead of `CASE WHEN SUM(...)`** - both do
conditional aggregation, but `FILTER` reads cleaner and is the modern
Postgres way to do it. It's also what I use to hand-build pivot tables,
since Postgres has no native `PIVOT` keyword the way some other databases
do.

**Why two recursive CTEs** - one forecasts salary 3 years forward per role
(Q69), the other simulates an experience ladder (Q119). Recursive CTEs come
up a lot in SQL interviews, so I made sure to have two genuinely different
use cases instead of one copy-pasted twice.

**Why materialized views only for the heaviest query** - a materialized
view trades freshness for speed: it's a snapshot, not a live query, so it
needs a manual or scheduled `REFRESH`. I only used one, for the query that
actually needs the speed (`mv_role_region_year_stats`), instead of
materializing everything, which would just mean more things to keep in
sync.

## 4. How to actually run this

```bash
# 1. Create the database
createdb salary_dw

# 2. Load the schema, in order
psql -d salary_dw -f sql/ddl/01_create_schema_and_dims.sql
psql -d salary_dw -f sql/ddl/02_create_fact_table.sql
psql -d salary_dw -f sql/ddl/03_indexes.sql
psql -d salary_dw -f sql/ddl/04_views.sql
psql -d salary_dw -f sql/ddl/05_materialized_views.sql
psql -d salary_dw -f sql/ddl/06_functions_procedures_triggers.sql

# 3. Load the cleaned data (see docs/how_to_run.md for the full ETL steps)
# 4. Run any query file
psql -d salary_dw -f sql/queries/01_salary_distribution.sql
```

Full end-to-end setup (including the Python ETL steps that produce the data
these SQL files load) is in `docs/how_to_run.md`.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
