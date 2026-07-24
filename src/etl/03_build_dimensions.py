"""
03_build_dimensions.py
WAREHOUSE LAYER (part 1: dimensional modeling in pandas before DB load)

Transforms the flat staging fact table into a proper star schema:
  - dim_role_family, dim_job_title, dim_geography, dim_experience,
    dim_company_size, dim_employment_type, dim_remote_status, dim_source,
    dim_year
  - fact_salary  (surrogate-keyed, ready for `COPY` into Postgres)

Why build the star schema in pandas first, then load: it lets us unit-test
and inspect the dimensional model without needing a live DB connection, and
keeps the Postgres loader (04_load_warehouse_postgres.py) a "dumb", fast
bulk-COPY operation with no business logic in it -- a standard enterprise
pattern that separates transform from load.

Run:
    python src/etl/03_build_dimensions.py
"""

import sys
from pathlib import Path
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.etl.utils.logger import get_logger
from src.etl.utils.region_map import get_region

log = get_logger("build_dimensions")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAGING_DIR = PROJECT_ROOT / "data" / "staging"
WAREHOUSE_DIR = PROJECT_ROOT / "data" / "warehouse"
WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)

EXPERIENCE_RANK = {"Entry-level": 1, "Mid-level": 2, "Senior": 3, "Executive": 4}


def build_dim(df: pd.DataFrame, columns: list, key_name: str, extra_cols: dict = None) -> pd.DataFrame:
    """Generic surrogate-key dimension builder from unique combinations of columns."""
    dim = df[columns].drop_duplicates().reset_index(drop=True)
    dim.insert(0, key_name, range(1, len(dim) + 1))
    if extra_cols:
        for col, fn in extra_cols.items():
            dim[col] = dim[columns[0]].apply(fn)
    return dim


def main():
    log.info("=== WAREHOUSE LAYER: dimensional modeling started ===")
    df = pd.read_csv(STAGING_DIR / "stg_salary_fact.csv")
    log.info(f"Loaded staging fact table: {len(df):,} rows")

    # ---------- dim_role_family ----------
    dim_role_family = build_dim(df, ["role_family"], "role_key")
    log.info(f"dim_role_family: {len(dim_role_family)} rows")

    # ---------- dim_job_title (bridges to role_family) ----------
    dim_job_title = df[["job_title_raw", "role_family"]].drop_duplicates().reset_index(drop=True)
    dim_job_title = dim_job_title.merge(dim_role_family, on="role_family", how="left")
    dim_job_title.insert(0, "job_title_key", range(1, len(dim_job_title) + 1))
    dim_job_title = dim_job_title[["job_title_key", "job_title_raw", "role_key"]]
    log.info(f"dim_job_title: {len(dim_job_title)} rows")

    # ---------- dim_geography ----------
    dim_geography = df[["country", "city"]].drop_duplicates().reset_index(drop=True)
    dim_geography.insert(0, "geo_key", range(1, len(dim_geography) + 1))
    dim_geography["region"] = dim_geography["country"].apply(get_region)
    log.info(f"dim_geography: {len(dim_geography)} rows across "
             f"{dim_geography['region'].nunique()} regions")

    # ---------- dim_experience ----------
    dim_experience = df[["experience_level"]].drop_duplicates().dropna().reset_index(drop=True)
    dim_experience.insert(0, "experience_key", range(1, len(dim_experience) + 1))
    dim_experience["seniority_rank"] = dim_experience["experience_level"].map(EXPERIENCE_RANK).fillna(0).astype(int)

    # ---------- dim_company_size ----------
    dim_company_size = build_dim(df, ["company_size"], "company_size_key")

    # ---------- dim_employment_type ----------
    dim_employment_type = build_dim(df, ["employment_type"], "employment_type_key")

    # ---------- dim_remote_status ----------
    dim_remote_status = build_dim(df, ["remote_status"], "remote_key")

    # ---------- dim_source ----------
    dim_source = df[["data_source", "measurement_type"]].drop_duplicates().reset_index(drop=True)
    dim_source.insert(0, "source_key", range(1, len(dim_source) + 1))

    # ---------- dim_year ----------
    dim_year = build_dim(df, ["work_year"], "year_key")

    # ---------- fact_salary : join everything back to surrogate keys ----------
    fact = df.merge(dim_job_title[["job_title_key", "job_title_raw"]], on="job_title_raw", how="left") \
             .merge(dim_role_family, on="role_family", how="left") \
             .merge(dim_geography[["geo_key", "country", "city"]], on=["country", "city"], how="left") \
             .merge(dim_experience[["experience_key", "experience_level"]], on="experience_level", how="left") \
             .merge(dim_company_size, on="company_size", how="left") \
             .merge(dim_employment_type, on="employment_type", how="left") \
             .merge(dim_remote_status, on="remote_status", how="left") \
             .merge(dim_source, on=["data_source", "measurement_type"], how="left") \
             .merge(dim_year, on="work_year", how="left")

    fact_salary = fact[[
        "record_id", "job_title_key", "role_key", "geo_key", "experience_key",
        "company_size_key", "employment_type_key", "remote_key", "source_key",
        "year_key", "salary_usd", "salary_inr", "remote_ratio", "is_salary_outlier",
    ]].rename(columns={"record_id": "source_record_id"})
    fact_salary.insert(0, "fact_id", range(1, len(fact_salary) + 1))

    # experience_key is nullable (92 rows have unknown experience_level), so
    # pandas silently upcasts the whole column to float64 once a NaN is
    # present in an otherwise-integer column -- that writes "1.0" instead
    # of "1" to the CSV, which Postgres's COPY rejects for an INTEGER
    # column (COPY does not do the implicit float->int cast a normal
    # INSERT would). Pandas' nullable Int64 dtype keeps real keys as clean
    # integers and writes NaN as a true empty field (-> NULL on COPY).
    fact_salary["experience_key"] = fact_salary["experience_key"].astype("Int64")

    # Referential integrity check before writing anything
    n_missing_fk = fact_salary[[
        "job_title_key", "role_key", "geo_key", "company_size_key",
        "employment_type_key", "remote_key", "source_key", "year_key",
    ]].isnull().any(axis=1).sum()
    if n_missing_fk > 0:
        log.warning(f"{n_missing_fk} fact rows have at least one unresolved FK "
                    f"(likely experience_level = 'Unknown'/null) -- these will load "
                    f"with NULL FK, which the schema allows for experience_key only")
    else:
        log.info("All foreign keys resolved cleanly")

    # ---------- write everything ----------
    tables = {
        "dim_role_family": dim_role_family, "dim_job_title": dim_job_title,
        "dim_geography": dim_geography, "dim_experience": dim_experience,
        "dim_company_size": dim_company_size, "dim_employment_type": dim_employment_type,
        "dim_remote_status": dim_remote_status, "dim_source": dim_source,
        "dim_year": dim_year, "fact_salary": fact_salary,
    }
    for name, tbl in tables.items():
        out_path = WAREHOUSE_DIR / f"{name}.csv"
        tbl.to_csv(out_path, index=False)
        log.info(f"Wrote {name}: {len(tbl):,} rows -> {out_path.name}")

    log.info("=== WAREHOUSE LAYER: dimensional modeling complete ===")
    return tables


if __name__ == "__main__":
    main()
