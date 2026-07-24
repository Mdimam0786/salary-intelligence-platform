## Project Demo

### Streamlit Application
## 🚀 Live Demo

- 🌐 **Live Streamlit App:** [add your Streamlit Cloud URL here once deployed](docs/deployment_guide.md#3-streamlit-community-cloud)
- 📊 **Download Power BI Dashboard:** [salary_intelligence_platform.pbix](powerbi/salary_intelligence_platform.pbix) *(build it locally first - see `powerbi/README.md`)*
- 🎥 **Watch Application Walkthrough:** [app.mp4](docs/app.mp4) *(add once recorded)*

# Salary Intelligence Platform

![Python](https://img.shields.io/badge/Python-3.11-blue) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue) ![License](https://img.shields.io/badge/License-MIT-green) ![Power BI](https://img.shields.io/badge/Power%20BI-DAX-yellow) ![Streamlit](https://img.shields.io/badge/Streamlit-App-red) ![scikit--learn](https://img.shields.io/badge/scikit--learn-ML-orange) ![SHAP](https://img.shields.io/badge/SHAP-Explainability-9cf)

This is a full analytics project I built around 71,531 real salary records across 94 countries and 12 data/analytics role families. It goes from two raw CSVs, through a PostgreSQL star-schema warehouse, into statistics, six machine learning modules, and a 17-page Power BI dashboard, plus a live Streamlit app on top of all of it.

I wanted this to cover the whole analytics stack, not just a notebook with some charts - data engineering, SQL, stats, ML, and BI, the way these things actually get built.

**Relevant for:** Data Analyst · BI Developer · Analytics Engineer · Data Scientist · ML Engineer roles.

---

## A few things this project actually produced

| Salary distribution | Remote-work premium by role | SHAP - regression model |
|---|---|---|
| ![Salary distribution](notebooks/figures/00_salary_distribution_and_box.png) | ![Remote premium by role](notebooks/figures/03_remote_premium_by_role.png) | ![SHAP summary](ml/reports/shap_summary_plot.png) |

More charts in [`notebooks/figures/`](notebooks/figures/) (22 charts across all 7 notebooks) and [`ml/reports/`](ml/reports/) (regression, classification, segmentation, and anomaly-detection plots).

---

## Why this isn't just another "tech salary" notebook

A lot of portfolio projects on this topic stop at a notebook with a few plots. I wanted mine to go further:

- **Two raw sources, investigated before merging** - I didn't just concat them. I found they share heavily overlapping lineage (the same salary records show up in both), and made a deliberate call to keep one as canonical and the other as an independent benchmark, instead of silently double-counting rows.
- **A real database, not a pandas DataFrame pretending to be one** - a proper 9-dimension + 1-fact star schema, loaded into PostgreSQL, queried with **125 real SQL scripts** (window functions, recursive CTEs, hand-built pivots, materialized views).
- **I ran real statistical tests, and reported what actually happened** - ANOVA, chi-square, Welch's t-test, Levene's test, confidence intervals, correlation - with a surprising result kept in rather than smoothed over (see [What I found](#what-i-found) below).
- **I ran actual experiments, not just assumptions** - does indexing help at this data size? (measured: no, 0.94x). Does class-balancing improve the classifier? (measured: it helps minority recall but lowers macro-F1, so it wasn't shipped). Every experiment is reported with its real result, whichever direction it went.
- **I actually loaded the full dataset into a real PostgreSQL instance and ran all 125 queries end to end**, not just read the SQL back to myself. That caught 5 real bugs a read-through never would have - a `ROUND()` type mismatch, a nullable foreign key silently corrupted by pandas, a `COPY` command that didn't account for a default-valued column, a stored procedure that failed from any new connection because Postgres doesn't carry over a session's `search_path`, and a self-join that looked "fine at this scale" in a comment but actually hung for minutes because it joined raw rows instead of pre-aggregated ones. All five are written up with the actual fix in [`docs/how_to_run.md`](docs/how_to_run.md#real-bugs-i-found-and-fixed-not-hypothetical---all-hit-live).
- **The unsupervised layer went beyond a simple prediction** - KMeans segmentation (k chosen by silhouette score, not a guess), Isolation Forest anomaly detection cross-checked against the ETL's own outlier flag, and real SHAP values sitting alongside permutation importance, not instead of it.
- **Every proxy metric says so in its own name and docs** - the cost-of-living index, the title-mined "skill" tags, and the skill-premium score are all clearly labeled as approximations, with sample sizes attached, not presented as exact facts.

---

## What I found

- **Remote-work pay is *not* statistically significant overall** (Welch's t-test, p=0.146) - it actually flips sign depending on the role, which is exactly why every remote-pay chart in this project slices by role instead of showing one blanket number.
- **The two raw source files turned out to share overlapping lineage**, confirmed by a real quantitative join (not a guess) - so one was kept canonical and the other treated as an independent benchmark set instead of both being merged and double-counted.
- **Adding job-title detail via a leakage-safe, cross-fitted target encoder gave a real, measured R² improvement** (0.465 → 0.484) for the salary regression model - tested, not assumed.
- **Isolation Forest found 682 rows that a simple percentile-based outlier check would have missed entirely** - unusual only when several features are considered together, which is exactly the case a single-column rule can't catch.
- **India's median salary sits dramatically lower than the US's in nominal USD terms** - I checked this against the real INR/USD exchange rate before trusting it, and it holds (~86.5 rate, consistent across 6,496 rows). It's a real market effect, not a currency bug.
- Full write-ups: [`docs/ml_model_card.md`](docs/ml_model_card.md), [`docs/statistics_guide.md`](docs/statistics_guide.md), [`docs/business_insights.md`](docs/business_insights.md) (100 findings)

---

## How it's put together

```
Raw Data (2 CSVs: fact_salary_unified, salaries_clean)
        │
        ▼
Python ETL (ingest → clean/reconcile → build dimensions)
        │
        ▼
PostgreSQL 16 - Star Schema
  (fact_salary +
   dim_role_family, dim_job_title, dim_geography, dim_experience,
   dim_company_size, dim_employment_type, dim_remote_status,
   dim_source, dim_year)
        │
   ┌────┼──────────────────┬───────────────────┐
   ▼    ▼                  ▼                   ▼
125 SQL       Python EDA &          Python ML
Queries /     Statistical            (regression, classification,
Views /       Analysis               recommendation, segmentation,
Mat. Views                           anomaly detection, SHAP)
   │                                        │
   └──────────────┬─────────────────────────┘
                   ▼
         Power BI (6 DAX files, 17-page
         executive dashboard)
                   │
                   ▼
         Streamlit App (7 tabs) + GitHub Portfolio
```

---

## Tech stack

Python 3.11 (pandas, scikit-learn, SHAP, scipy, statsmodels), PostgreSQL 16, SQL (window functions, recursive CTEs, materialized views, triggers), Power BI (DAX, star schema modeling), Streamlit, Git.

---

## Data sources

| Dataset | Rows | Role in this project |
|---|---|---|
| `fact_salary_unified.csv` | 77.7K raw | Canonical source - richer geography (country + city) and explicit source lineage (`data_source`, `measurement_type`) |
| `salaries_clean.csv` | 71.2K raw | Kept as an independent benchmark/validation set, not merged into the main pipeline, after a quantitative join showed heavy overlap with the file above |

**One thing worth flagging:** this dataset blends self-reported salaries and scraped job-posting ranges from multiple sources across 2020-2025. Every "trend" or "premium" claim in this project is scoped to what these specific sources actually show - not a claim about the entire global data-jobs market.

Full reasoning for this decision is in [`docs/data_dictionary.md`](docs/data_dictionary.md) and Notebook 00 ([`notebooks/00_data_loading_and_cleaning.ipynb`](notebooks/00_data_loading_and_cleaning.ipynb)).

---

## Project structure

```
salary-intelligence-platform/
├── data/{raw,staging,warehouse,features,quality_reports}/
├── src/
│   ├── etl/                 # ingest, clean/reconcile, build dimensions,
│   │                         # load warehouse, feature engineering
│   └── analysis/             # statistics_report.py - hypothesis testing
├── sql/
│   ├── ddl/                 # schema, fact/dim tables, views, functions
│   └── queries/              # 125 business queries across 11 theme files
├── ml/                       # regression, classification, recommendation,
│                             # segmentation, anomaly detection, SHAP,
│                             # deployment-ready inference pipeline
├── powerbi/                  # 6 DAX files + page-by-page build guide
├── streamlit_app/             # live app (7 tabs)
├── notebooks/                # 7 sequential notebooks mirroring the pipeline
│                             # (cleaning → EDA → warehouse → SQL →
│                             #  features → ML → segmentation/anomaly/SHAP)
├── docs/                     # 20 guides - architecture, data dictionary,
│                             # SQL/ML/stats/Streamlit guides, business
│                             # insights, interview prep, FAQ
├── .env.example
└── requirements.txt
```

---

## Running it yourself

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Data engineering
python src/etl/01_ingest_raw.py
python src/etl/02_clean_and_reconcile.py
python src/etl/03_build_dimensions.py

# Database (make sure PostgreSQL is installed and running)
createdb salary_dw
cp .env.example .env   # then edit .env with your password
export $(cat .env | xargs)
python src/etl/04_load_warehouse_postgres.py
psql salary_dw -f sql/queries/01_salary_distribution.sql

# Analysis
python src/etl/05_feature_engineering.py
python src/analysis/statistics_report.py

# ML
python ml/01_train_salary_regression.py
python ml/02_salary_classification.py
python ml/03_role_and_skill_recommendation.py "Data Scientist" "IN" "Senior"
python ml/04_employee_segmentation.py
python ml/05_anomaly_detection.py
python ml/06_model_explainability_shap.py   # optional, needs: pip install shap
```

For Power BI: open Power BI Desktop, import the tables from the `salary_dw` PostgreSQL database, then follow `powerbi/README.md` and `docs/powerbi_build_guide.md`.

Full step-by-step version with PostgreSQL install instructions and VS Code setup: **[`docs/how_to_run.md`](docs/how_to_run.md)**.

> **Read `docs/ml_model_card.md` before an interview** - it has the real R² (~0.484, up from 0.465 after a leakage-safe title encoding - a real, measured improvement), plus an honest negative result from a class-balancing experiment that didn't actually help and so wasn't shipped. It also explains the classification accuracy properly: 38.8% exact-match, 75.0% within one band, which is the number that actually matters here.

---

## Live version (Streamlit)

Power BI is the primary dashboard for this project, and I also built a Streamlit application (7 tabs: Salary Predictor, Market Dashboards, Career & Skills, Statistics, Segments & Anomalies, Model Insights, About & Data Quality) so the project can be explored in a browser, running on the actual trained models, not fake numbers.

- 🌐 **Live Streamlit App:** [add your Streamlit Cloud URL here once deployed](docs/deployment_guide.md#3-streamlit-community-cloud)
- 📊 **Power BI Dashboard (.pbix):** [powerbi/salary_intelligence_platform.pbix](powerbi/salary_intelligence_platform.pbix)
- 🎥 App walkthrough video: [add once recorded](docs/app.mp4)

Setup instructions are available in [`streamlit_app/README.md`](streamlit_app/README.md) and [`docs/streamlit_guide.md`](docs/streamlit_guide.md).

## Docs

- [`docs/data_dictionary.md`](docs/data_dictionary.md) - every staging column, plus the cleaning decisions behind it
- [`docs/star_schema.md`](docs/star_schema.md) - ER diagram + why a star schema
- [`docs/sql_guide.md`](docs/sql_guide.md) - guide to the 125-query SQL library
- [`docs/feature_dictionary.md`](docs/feature_dictionary.md) - every ML feature, formula, and caveat
- [`docs/statistics_guide.md`](docs/statistics_guide.md) - every hypothesis test explained in plain language
- [`docs/ml_model_card.md`](docs/ml_model_card.md) - model metrics, leakage check, what wasn't built and why
- [`docs/streamlit_guide.md`](docs/streamlit_guide.md) - guide to all 7 tabs of the app
- [`docs/powerbi_build_guide.md`](docs/powerbi_build_guide.md) - page-by-page spec for all 17 dashboard pages
- [`docs/business_insights.md`](docs/business_insights.md) - 100 findings across 13 categories
- [`docs/interview_questions.md`](docs/interview_questions.md) - rehearsed Q&A across every phase
- [`docs/faq.md`](docs/faq.md) - common setup and methodology questions
- [`docs/developer_guide.md`](docs/developer_guide.md) - how to extend the project
- [`notebooks/`](notebooks/) - 7 sequential notebooks (`00_data_loading_and_cleaning` → `06_segmentation_anomaly_and_explainability`) mirroring the pipeline step by step, useful if you'd rather review the build in order than jump straight to the reports
- Full index of all 20 docs: [`docs/README.md`](docs/README.md)

## Future work

- Deploy the Streamlit app publicly (Streamlit Community Cloud)
- Replace the hand-written region-mapping dictionary with a proper ISO country-to-region reference table (closes the last few "Other"-bucket rows)
- Apply a proper time-series model (ARIMA/Prophet) once more historical years of data are available, to replace the current recursive-CTE trend-extrapolation forecast
- Add ordinal-aware classification for the salary-band model, since most misclassifications are already "off by one adjacent band"

## License

The code in this repository is licensed under the [MIT License](LICENSE) - free to use, modify, and distribute. The two source datasets each carry their own original licensing terms - see `docs/data_dictionary.md` for attribution.

## Author

**Md Imamuddin**
GitHub: [github.com/Mdimam0786](https://github.com/Mdimam0786) · LinkedIn: [md-imamuddin](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · Email: mdimamuddinf786@gmail.com

If you have questions about any part of this build - the schema decisions, the stats, the modeling trade-offs - I documented my reasoning throughout `docs/` and I'm happy to walk through any of it.
