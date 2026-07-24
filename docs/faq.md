# Frequently Asked Questions

## General

**Q: What is this project actually?**
An end-to-end salary analytics platform for data/analytics jobs. It goes
from raw scraped/self-reported salary data, through a PostgreSQL star
schema and 125 SQL queries, through statistical testing and 7 machine
learning modules, into a 17-page Power BI report and a 7-tab Streamlit
app. Every layer reads from the layer before it - nothing is hardcoded
twice.

**Q: How big is the dataset?**
71,531 raw rows, 70,092 after removing outliers, across 94 countries and
12 role families, covering work years 2020 through 2025.

**Q: Is this real production data?**
It's real public salary data (scraped job listings and self-reported
figures), not a synthetic/toy dataset. It's also not a licensed
enterprise compensation dataset - see `docs/data_dictionary.md` for
exactly where each source came from and how it was cleaned.

## Setup

**Q: Do I need PostgreSQL to run any of this?**
Only for the SQL layer (`sql/ddl/`, `sql/queries/`). The ETL pipeline, ML
models, and Streamlit app all read from CSV files in `data/` and don't
require a database connection to run. Full setup steps are in
`docs/how_to_run.md`.

**Q: The Streamlit app shows a "Setup needed" screen - what do I do?**
That screen means the feature store or trained models aren't on disk yet.
It lists the exact commands to run, in order, from the project root. Run
those, then reload the app.

**Q: I get a `shap` import error when running `06_model_explainability_shap.py`.**
That script is written to skip itself gracefully with a log message if
`shap` isn't installed - the rest of the pipeline still works without it.
To actually use it: `pip install shap` and re-run the script.

**Q: Why does `requirements.txt` list xgboost and lightgbm if they're not
used anywhere?**
They're there for anyone who wants to swap them into `ml/ml_utils.py`'s
`MODELS` dictionary later. The shipped model uses scikit-learn's
`HistGradientBoostingRegressor`, which is the same underlying algorithm
family (histogram-based gradient boosting), so the project runs with no
extra native dependencies to compile.

## Data & Methodology

**Q: Why median instead of average everywhere?**
Salary data is right-skewed (a small number of very high earners pull the
average up) - confirmed statistically in `docs/statistics_guide.md`
section 1. Median is the more honest "typical person" number.

**Q: What does "skill tag" actually mean in this project?**
It's a keyword found inside the raw job title text (e.g. "cloud",
"leadership", "architecture") - not a real, separate skills field. The
source data has no dedicated skills column. This gets repeated in several
docs because it's the single easiest thing to misread about this project.

**Q: Why do some skill-tag premiums look backwards (e.g. "Cloud" showing a
negative premium)?**
Because the tags are unweighted for region and seniority - see
`docs/business_insights.md` insight #38 for the full explanation. It's a
confound in the raw tag-vs-pay comparison, not a claim that cloud skills
actually reduce pay.

**Q: Is the cost-of-living index real?**
It's an illustrative reference table (`src/etl/utils/cost_of_living_reference.py`),
not a licensed API. Every place it's used in the app or docs flags this
directly.

**Q: Why is India's median salary so much lower than the US's?**
It's a real, verified currency and market-rate effect, checked directly
against the ~86.5 INR/USD exchange rate at the time the data was compiled
- not a data bug. Full reconciliation check is in
`docs/business_case_study.md`.

## Machine Learning

**Q: How good are the models, honestly?**
Regression: test R² ≈ 0.484 (over half of salary variance still isn't
explained by the model's inputs). Classification: 38.8% exact-band
accuracy, but 75% land within one adjacent band. Both numbers, and what
they mean in plain language, are in `docs/ml_model_card.md`.

**Q: Why isn't there a full-blown time-series forecasting model?**
Only 6 years of yearly data exist. A proper time-series model needs more
history than that to meaningfully beat the simple recursive-CTE baselines
already built directly in SQL (`sql/queries/07_career_progression_and_forecasting.sql`
and `11_market_benchmarking_advanced.sql`).

**Q: What's the difference between the SHAP page and the Model Insights
page in Streamlit?**
Model Insights shows permutation importance (how much the model gets
worse if you shuffle one feature - global, cheap, works for any model).
Segments & Anomalies shows real SHAP values (exact per-row dollar
breakdown for tree models). They answer related but different questions,
and both are kept since neither one replaces the other.

**Q: Why KMeans for segmentation instead of a fancier clustering algorithm?**
Speed on 70,000+ rows and easy-to-explain cluster centers mattered more
here than squeezing out a marginally better internal score. The full
reasoning is in `docs/ml_model_card.md` section 4.

## Using the Streamlit app

**Q: Are my bookmarked roles saved permanently?**
No - they're stored in the browser session only (`st.session_state`), not
a database. Export them to CSV/Excel before you close the tab if you want
to keep them.

**Q: Can I download the charts, not just the tables?**
Yes - every chart in the Market Dashboards tab has a "Download chart
(PNG)" button, plus Plotly's own built-in camera icon in the chart's
hover toolbar.

**Q: Why does the salary predictor ask for an exact job title AND a role
family?**
Role family drives the classification model (which only uses the "raw"
feature set). The exact title adds extra signal to the regression model
through a cross-fitted target encoder, which measurably improved its test
R² - see `docs/ml_model_card.md` for the leakage-safety check behind that
choice.

## Contributing / extending

**Q: I want to add a new data source. Where do I start?**
`docs/how_to_run.md` for the pipeline order, `docs/data_dictionary.md` for
the cleaning rules already applied, and `docs/star_schema.md` for how a
new dimension table would slot into the existing warehouse without
reworking the fact table.

**Q: I want to add a new ML model. Where does it go?**
Follow the numbering convention in `ml/` (01 through 07 already exist) and
reuse `ml/ml_utils.py`'s shared feature-selection logic instead of
duplicating it. See `docs/developer_guide.md` for the full pattern.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
