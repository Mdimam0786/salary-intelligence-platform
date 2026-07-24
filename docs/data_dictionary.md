# Data Dictionary - `stg_salary_fact`

This is the cleaned staging table that `src/etl/02_clean_and_reconcile.py`
produces. One row = one salary observation (a person/role/year combination
that came from a source file, either self-reported or scraped from a
posting).

| Column | Type | Description | Notes / Business Rule |
|---|---|---|---|
| record_id | int | Original source row identifier | Not unique across sources on its own - use with `data_source` |
| job_title_raw | string | Raw job title as scraped/reported | Nulls filled with `"Unspecified"` |
| role_family | string | Standardized role grouping (Data Scientist, Data Engineer, Data Analyst, ML Engineer, AI Engineer, Data Architect, BI Analyst/Developer, Data/Analytics Leadership, Product Analytics, Other) | Backfilled from the raw title with a rule-based classifier wherever the source just said "Other" |
| country | string | ISO-ish 2-letter country code | Upper-cased, trimmed |
| city | string | City name | `"Unspecified"` where missing |
| experience_level | string | Entry-level / Mid-level / Senior / Executive | `"Unknown"` is treated as missing |
| work_year | int | Year the salary applies to | Missing values filled with the dataset's most common year (2025) |
| salary_usd | float | Annualized salary in USD | The main number used for analysis |
| salary_inr | float | Annualized salary in INR | Mostly present for India rows |
| remote_ratio | float | % of work done remotely (-1 = unknown) | -1 is a placeholder - it does NOT mean 0% |
| remote_status | string | On-site / Hybrid / Remote / Unknown | Worked out from `remote_ratio` |
| company_size | string | Small / Medium / Large / Unknown | |
| employment_type | string | Full-time / Part-time / Contract / Freelance | |
| data_source | string | Which source system the row came from (e.g. `ai_jobs_net_global`, `naukri_tech2026`) | Important for tracing where a number came from |
| measurement_type | string | `self_reported_actual` vs `posted_range` | Tells you whether it's a real paid salary or just a job-ad's posted range - posted ranges tend to run different from actual pay |
| is_salary_outlier | bool | A flag, not a filter | True if the row is outside the 1st–99th percentile of `salary_usd`. Kept in the data (not dropped) so anyone using it downstream can choose to exclude it or not |

## The data-quality decisions worth knowing (good interview material)

1. **Two raw files, one fact table.** `salaries_clean.csv` did NOT get
   merged into the fact table, because it overlaps heavily with the same
   underlying data as `fact_salary_unified.csv`'s `ai_jobs_net_global`
   rows - merging them naively would have double-counted a lot of records.
   I kept it separate instead, as an independent benchmark set I can use
   later to sanity-check the models.
2. **Outliers get flagged, not deleted.** Deleting extreme salaries quietly
   changes conclusions like "highest paying country" with no way to trace
   why the number moved. Flagging keeps everything reproducible.
3. **6,215 exact duplicate rows removed**, based on a business key (title,
   country, city, experience, year, salary, source). I checked these were
   the same posting scraped twice, not real repeat observations.
4. **142 missing `work_year` values** got filled with the dataset's most
   common year (2025) instead of dropped - dropping them would have biased
   the India/Naukri subset (where most of these nulls came from) out of
   any time-based analysis.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
