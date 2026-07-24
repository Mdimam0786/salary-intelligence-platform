# Folder Structure

A map of every top-level folder in this repo and what actually lives in
it. Written so a new contributor (or a future version of me) can find
anything in under a minute without opening every file.

```
salary-intelligence-platform/
│
├── data/                       Everything the pipeline reads or writes
│   ├── raw/                    Untouched source extracts, exactly as downloaded
│   ├── staging/                Cleaned but not yet warehouse-shaped
│   ├── warehouse/               CSV mirror of every dimension + fact table
│   ├── features/                feature_store.csv - the ML layer's single input
│   └── quality_reports/         Data profiling output + statistics_report.json
│
├── src/                        All Python ETL and analysis code
│   ├── etl/
│   │   ├── 01_ingest_raw.py            Reads raw files, profiles them
│   │   ├── 02_clean_and_reconcile.py   Cleaning rules, source reconciliation
│   │   ├── 03_build_dimensions.py      Builds the 9 dimension tables
│   │   ├── 04_load_warehouse_postgres.py  Loads everything into PostgreSQL
│   │   ├── 05_feature_engineering.py   Builds feature_store.csv for ML
│   │   └── utils/                      Shared helpers (logger, region map,
│   │                                    cost-of-living reference, title
│   │                                    keyword tagging, validation)
│   └── analysis/
│       └── statistics_report.py        Hypothesis tests, effect sizes, CIs
│
├── sql/
│   ├── ddl/                    Schema, fact/dim tables, indexes, views,
│   │                            materialized views, functions/procedures/triggers
│   └── queries/                125 business queries across 11 theme files
│
├── ml/
│   ├── ml_utils.py              Shared feature-set logic (used by every script)
│   ├── 01_train_salary_regression.py
│   ├── 02_salary_classification.py
│   ├── 03_role_and_skill_recommendation.py
│   ├── 04_employee_segmentation.py
│   ├── 05_anomaly_detection.py
│   ├── 06_model_explainability_shap.py
│   ├── 07_inference_pipeline.py         Deployment-ready serving class
│   ├── models/                          Every trained model, saved as .joblib
│   └── reports/                         Every metric, plot, and comparison CSV
│
├── streamlit_app/
│   ├── app.py                   The 7-tab application
│   └── theme.py                 CSS + reusable UI components (presentation only)
│
├── powerbi/
│   ├── dax/                     DAX measure definitions, documented
│   └── README.md                Page-by-page build spec
│
├── notebooks/                   Beginner-friendly, markdown-heavy walkthroughs
│   └── figures/                 Saved plot images referenced by the notebooks
│
├── docs/                        Every guide - see docs/README.md for the index
│   └── learning/                 Line-by-line notes on the trickier code
│
├── .streamlit/
│   └── config.toml               App theme colors for Streamlit Cloud
│
├── logs/                         Runtime logs from the ETL/ML scripts
├── requirements.txt              Every Python dependency, with notes on why
├── .env.example                  Template for local environment variables
└── README.md                     Project overview and quick-start
```

## Why it's organized this way

Each top-level folder maps to one layer of the pipeline, in the same
order data actually flows through the project: `data/` holds every stage
of the data itself, `src/` is the code that moves data between those
stages, `sql/` and `ml/` are the two analytics layers built on top of the
warehouse and feature store, and `streamlit_app/` + `powerbi/` are the two
presentation layers on top of everything else. `docs/` sits outside that
flow by design - it explains the whole thing rather than being part of
the pipeline itself.

## Naming convention

Numbered scripts (`01_`, `02_`, ...) run in that exact order and depend on
the previous number's output already existing on disk. That's a
deliberate choice - it makes the pipeline's dependency order visible just
from `ls`, without needing to open a single file first.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
