# SQL Analytics Library - 125 queries

All queries run against `salary_dw` (see `sql/ddl/` for schema, load first).
Organized by business theme so each file maps to one or more Power BI pages.

| File | Theme | Powers BI page(s) | Count |
|---|---|---|---|
| `01_salary_distribution.sql` | Distribution shape, percentiles, outliers | Salary Intelligence, Data Quality | 10 |
| `02_ranking_and_topn.sql` | Rankings, dynamic Top-N, quartiles | Executive Overview, Geographic Intelligence | 10 |
| `03_trends_yoy_and_moving_average.sql` | YoY growth, moving averages, hiring velocity | Global Market Intelligence | 10 |
| `04_salary_premium_analysis.sql` | Remote/experience/company/title premiums, competitiveness indices | Salary Intelligence, Skill Intelligence | 12 |
| `05_geographic_intelligence.sql` | Region/country/city analysis, India deep-dive | India Market Intelligence, Geographic Intelligence | 12 |
| `06_remote_work_intelligence.sql` | Remote adoption trends and pay effects | Career Intelligence | 8 |
| `07_career_progression_and_forecasting.sql` | Career ladders, recursive-CTE forecast, opportunity scores | Career Intelligence, ML Insights | 10 |
| `08_kpis_data_quality_and_persona_dashboards.sql` | Executive KPIs, data quality, recruiter/job-seeker views | Executive KPI, Data Quality, Recruiter, Job Seeker | 8 |
| `09_salary_bands_pivoting_cohorts.sql` | Salary bands, manual pivots (FILTER), cohort analysis | Salary Intelligence, HR Overview | 15 |
| `10_company_and_employment_intelligence.sql` | Company size, employment type, contractor vs full-time pay gaps | Company Intelligence | 15 |
| `11_market_benchmarking_advanced.sql` | Benchmarking index, z-scores, IQR outliers, CI, keyword-title premiums | Market Trends, ML Explainability | 15 |
| **Total** | | | **125** |

## SQL techniques demonstrated (interview checklist)

- Window functions: `RANK`, `DENSE_RANK`, `ROW_NUMBER`, `NTILE`, `LAG`, `LEAD`, `FIRST_VALUE`, `SUM() OVER`, moving-average and running-total frames (`ROWS BETWEEN ... PRECEDING`)
- CTEs, including **two recursive CTEs** (Q69 - multi-year forecast, Q119 - experience-ladder projection)
- `PERCENTILE_CONT` for true statistical medians/quartiles (not `AVG` misused as median)
- `FILTER (WHERE ...)` for conditional aggregation instead of verbose `CASE WHEN SUM` - also used to hand-build **pivot tables** (Q84–Q86, Q92, Q99) since Postgres has no native `PIVOT` keyword
- `DISTINCT ON` for "top row per group" (Q53)
- Self-joins for all-pairs comparison (Q72, Q110)
- `CASE WHEN` salary-band bucketing and `NTILE(5)` quintile bucketing side by side (Q81–Q82), plus a band-migration/cohort table (Q87–Q91, Q95)
- Statistics-flavoured SQL: z-scores, IQR outlier bounds, 95% confidence intervals, variance ratios, mean-vs-median skew check (Q113, Q114, Q122, Q123, Q121)
- Composite business-KPI formulas built from raw window/aggregate output (Q73, Q78, Q109, Q125)
- Custom SQL functions (`fn_salary_percentile_rank`, `fn_country_salary_index`) called directly from queries (Q67, Q68, Q111, Q112)

## Known limitations, explained up front

The dataset is **cross-sectional, not longitudinal** - there's no
person-level ID linking one individual across years. So the "career
progression" queries (file 07) are really cohort/aggregate comparisons,
not actual individual career trajectories. I call this out in the file
header too, and it's worth saying the same way in an interview: it's an
honest handling of what the data actually is, not a shortcut I took.

Same idea with skills: there's no discrete "skills" column (Python, SQL,
Spark, etc.) in the source data, only job titles and role families. The
queries labeled "skill premium" (Q36-Q37) are really a title-level proxy,
and I document that directly. A real skill-premium model would need either
a properly skills-tagged dataset or NLP pulled from job descriptions - a
reasonable next step, noted in `docs/data_dictionary.md`.

## Run any query

```bash
psql "$DATABASE_URL" -f sql/queries/01_salary_distribution.sql
```
Or paste directly into your Postgres client / DBeaver / pgAdmin against the
`salary_dw` schema.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
