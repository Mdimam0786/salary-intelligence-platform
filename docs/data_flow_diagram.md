# Data Flow Diagram

Shows how a single record physically moves through the system, end to end.

```mermaid
sequenceDiagram
    participant Raw as Raw CSV
    participant Clean as Cleaning Script
    participant Stage as stg_salary_fact.csv
    participant Dims as Dimension Builder
    participant PG as PostgreSQL salary_dw
    participant Feat as Feature Store
    participant ML as ML Models
    participant BI as Power BI
    participant App as Streamlit App

    Raw->>Clean: raw row (job_title_raw, country, salary_usd, ...)
    Clean->>Clean: dedup check, null handling,<br/>role reclassification, outlier flag
    Clean->>Stage: cleaned row + is_salary_outlier flag
    Stage->>Dims: cleaned row
    Dims->>Dims: lookup/create surrogate keys<br/>(role_key, geo_key, ...)
    Dims->>PG: fact_salary row + dim rows (COPY)
    Stage->>Feat: cleaned row
    Feat->>Feat: salary_band, seniority_rank,<br/>skill tags, col_index, premiums
    Feat->>ML: engineered row
    ML->>ML: train/predict (regression,<br/>classification, recommendation)
    PG->>BI: star-schema tables (Import mode)
    ML->>App: saved .joblib model
    BI->>BI: 17 dashboard pages, DAX measures
    App->>App: interactive salary predictor
```

## Data volume at each stage

| Stage | Row count | Column count |
|---|---|---|
| Raw (`fact_salary_unified.csv`) | 77,746 | 14 |
| Staging (`stg_salary_fact.csv`) | 71,531 (6,215 dupes removed) | 16 |
| Warehouse `fact_salary` | 71,531 | 14 (surrogate keys + measures) |
| Feature store | 71,531 | 40 |
| ML training set (outliers excluded) | 70,092 | 44 (post one-hot) |

## Refresh cadence (this is a portfolio project, so nothing's actually scheduled - but it's built so it could be)

If this were a real production system, I'd run it as a nightly Airflow/cron
job: `01_ingest_raw → 02_clean_and_reconcile → 03_build_dimensions →
04_load_warehouse_postgres → 05_feature_engineering → (weekly) retrain the
ML models → CALL sp_refresh_dashboard_data()`. Every script already logs
(`logger.py`) and validates its own output (`validation.py`), which is
exactly what a real scheduler would watch to catch failures.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
