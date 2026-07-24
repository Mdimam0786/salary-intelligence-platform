# Feature Dictionary - `data/features/feature_store.csv`

Built by `src/etl/05_feature_engineering.py` from `data/staging/stg_salary_fact.csv`.
Same grain as before - one row per salary observation - just with 24 new
engineered columns added (40 total).

| Feature | Type | Formula / source | Caveat |
|---|---|---|---|
| `salary_band` | categorical | 7 fixed USD bins, `<50K` → `300K+` | none |
| `seniority_rank` | int 1-4 | Entry=1 ... Executive=4 | NaN for 92 rows with unknown experience |
| `remote_index` | float 0-1 | `remote_ratio / 100` | NaN where remote status unknown (6,638 rows) - NOT the same as 0 (on-site) |
| `company_scale_score` | int 1-3 | Small=1, Medium=2, Large=3 | NaN for `Unknown` company size (6,638 rows) |
| `region` | categorical | Country → business region (see `region_map.py`) | none |
| `has_ml`, `has_ai`, `has_cloud`, `has_bigdata`, `has_bi`, `has_nlp_cv`, `has_leadership`, `has_architecture`, `has_analytics`, `has_engineering` | binary flags | Regex keyword match on `job_title_raw` | **Title-mined proxy, not a real skills taxonomy** - the source data has no skills column. A title without the keyword may still involve that skill; a title with it may be aspirational rather than actual work. |
| `skill_tag_count` | int | Sum of the 10 tag flags | Same caveat as above |
| `col_index` | float | Static reference table, US=100 baseline | **Illustrative placeholder, not a licensed cost-of-living API.** See `cost_of_living_reference.py` docstring - designed as a drop-in swap point for a real API (Numbeo/Mercer/ECA) in production. |
| `col_index_estimated` | bool | True if country fell back to the default constant | Be transparent about this flag in any report using `col_index` |
| `ppp_adjusted_salary_usd` | float | `salary_usd / (col_index / 100)` | Inherits the `col_index` caveat above |
| `skill_premium_score` | float | Sum of `premium_pct` (from `skill_tag_premiums.csv`) for each tag present, **restricted to tags with n≥100** | **Unadjusted / correlational, not causal.** Premiums are NOT controlled for country, experience level, or company size - e.g. `has_bigdata`'s -73% "premium" likely reflects that title showing up disproportionately in lower-paying subsets, not that "big data" skills are penalized. Phase 6's SHAP feature importance (a model-based, multi-variate estimate) is the more trustworthy skill-value signal - this SQL/feature-layer number is a simple, explainable first pass only. |
| `career_growth_score` | float | Role's Executive median salary ÷ Entry-level median salary | Two role families (Business Analyst, Data Architect) show scores **below 1** (Executive paying less than Entry in the raw data) - a real, surprising artifact of small executive-sample sizes for those roles (see `role_career_growth_scores.csv` for `n_entry`/`n_executive` and the `reliable_n_ge_30` flag), not a data error to be silently corrected. |
| `demand_score` | float 0-100 | Role's observation count that year, normalized against that year's busiest role | A volume proxy, not real hiring-velocity/job-posting-count data (which isn't in the source) |
| `market_competitiveness_index` | float | `(country×role median / global role median) × 100` | Ignores experience-level mix differences between countries - a country with more senior observations will look more "competitive" even at equal like-for-like pay |
| `market_opportunity_index` | float | `0.5 × YoY headcount growth% + 0.5 × YoY salary growth%`, per role×year | Same formula as Phase 3 SQL Q78 - kept identical on purpose so the ML feature and the BI KPI never silently diverge |

## Reference tables (also in `data/features/`)

- **`skill_tag_premiums.csv`** - includes `n_with_tag`, `n_without_tag`, and a
  `reliable_n_ge_100` flag. Always check this flag before quoting a premium
  number in a dashboard or resume bullet.
- **`role_career_growth_scores.csv`** - includes `n_entry`, `n_executive`,
  and `reliable_n_ge_30`.
- **`role_year_market_opportunity.csv`** - the role×year growth components
  behind `market_opportunity_index`.

## The rule I followed throughout this phase

Every feature that's really an approximation - cost of living, skill tags,
premiums - says so in its own column name and in this dictionary, with the
sample size and a reliability flag sitting right next to it, not buried in
a code comment somewhere. That's what makes this defensible in an
interview: if someone asks "how sure are you about this number," there's
already a real answer next to it instead of me having to guess on the
spot.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
