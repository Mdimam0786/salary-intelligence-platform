# System Architecture

## Layered architecture (Mermaid)

```mermaid
flowchart TB
    subgraph Sources["Raw Sources"]
        A1[fact_salary_unified.csv<br/>77,746 rows]
        A2[salaries_clean.csv<br/>71,197 rows<br/>kept as validation set]
    end

    subgraph Raw["Raw Layer - Phase 1"]
        B1["01_ingest_raw.py<br/>profiling, zero transformation"]
    end

    subgraph Clean["Cleaning Layer - Phase 1"]
        C1["02_clean_and_reconcile.py<br/>dedup, imputation, role classification,<br/>outlier flagging"]
        C2[(stg_salary_fact.csv<br/>71,531 rows)]
    end

    subgraph Warehouse["Warehouse Layer - Phase 2"]
        D1["03_build_dimensions.py<br/>star-schema builder"]
        D2[(PostgreSQL salary_dw<br/>1 fact + 9 dims + views<br/>+ mat. view + functions + triggers)]
    end

    subgraph Analytics["Analytics Layer - Phase 3"]
        E1["80 analytical SQL queries<br/>sql/queries/"]
    end

    subgraph Science["Data Science Layers - Phase 4-6"]
        F1["EDA + hypothesis testing<br/>notebooks/"]
        F2["Feature engineering<br/>src/etl/05_feature_engineering.py"]
        F3["ML models<br/>ml/ - regression, classification, recs"]
    end

    subgraph Consumption["Consumption Layer - Phase 7 & 9"]
        G1["Power BI - 17 dashboard pages"]
        G2["Streamlit app - public demo"]
    end

    A1 --> B1
    A2 -.->|"reference/validation only,<br/>NOT unioned"| F1
    B1 --> C1 --> C2
    C2 --> D1 --> D2
    D2 --> E1
    C2 --> F1
    C2 --> F2 --> F3
    D2 --> G1
    F3 --> G2
    E1 --> G1
```

## Why it's built this way, not simpler

- **Raw and Cleaning are two separate scripts, not one.** That way, if I
  find a bug in the cleaning logic later, I can re-run it against the
  original untouched raw data instead of having to re-download or re-scrape
  anything. The raw layer's profiling report also stays as a record of
  exactly what came in originally.
- **The warehouse is real PostgreSQL, not just CSVs.** SQL window functions,
  materialized views, and stored procedures are things I actually wanted to
  practice and show - a CSV-only pipeline wouldn't let me do any of that.
- **Feature engineering reads from the staging file, not the warehouse.**
  The Phase 5 feature store is built straight from `stg_salary_fact.csv` in
  pandas instead of going back through Postgres, since the ML side doesn't
  need SQL's relational guarantees, and pandas is just faster to iterate on
  while experimenting with features.
- **`salaries_clean.csv` never gets merged into the fact table.** This is a
  deliberate choice I carried through every phase (see decision #1 in
  `docs/data_dictionary.md`) so I don't double-count data that overlaps
  between the two source files.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
