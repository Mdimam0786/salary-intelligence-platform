"""
02_clean_and_reconcile.py
CLEANING + TRANSFORMATION LAYER

Business problem this solves:
We have TWO source extracts describing overlapping but non-identical
populations of salary records:

  - fact_salary_unified.csv  (77,746 rows) : richer grain -- has country,
    city, role_family, India-specific Naukri scrapes, both USD and INR.
  - salaries_clean.csv       (71,197 rows) : classic global tech-salary
    dataset, ungrouped job titles, but fully non-null and pre-labeled with
    salary_band / remote_status / is_analyst_role.

DECISION (documented for interviews): fact_salary_unified is the canonical
grain because it is the superset with the most granular geography and an
explicit `data_source` lineage column. salaries_clean is NOT unioned in
naively (that would double count rows -- both datasets derive largely from
the same public ai-jobs-net lineage). Instead:
  1. fact_salary_unified is cleaned and becomes the single fact table.
  2. The job_title -> role_family mapping logic proven out in salaries_clean
     lineage is reused as a rule-based classifier to backfill any remaining
     "Other" role_family rows.
  3. salaries_clean is kept as a SEPARATE benchmark/validation source (used
     later to sanity-check model predictions against an independent sample)
     rather than merged row-wise -- this avoids silent duplication, which is
     one of the most common real-world ETL bugs.

Run:
    python src/etl/02_clean_and_reconcile.py
"""

import sys
import re
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.etl.utils.logger import get_logger
from src.etl.utils.validation import (
    ValidationReport, check_no_negative_salary, check_salary_range,
    check_required_not_null, check_valid_categorical,
)

log = get_logger("clean_and_reconcile")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
STAGING_DIR = PROJECT_ROOT / "data" / "staging"
QUALITY_DIR = PROJECT_ROOT / "data" / "quality_reports"
STAGING_DIR.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------
# Rule-based role_family classifier (reused for "Other" backfill)
# ----------------------------------------------------------------------
ROLE_FAMILY_RULES = [
    (r"machine learning|ml engineer|mle\b", "ML Engineer"),
    (r"\bai\b|artificial intelligence", "AI Engineer"),
    (r"data scien|research scientist", "Data Scientist"),
    (r"data engineer|etl|pipeline", "Data Engineer"),
    (r"data analy|business analy|\banalyst\b", "Data Analyst"),
    (r"\bbi\b|business intelligence|power ?bi|tableau", "BI Analyst/Developer"),
    (r"architect", "Data Architect"),
    (r"head of|director|vp\b|chief|manager|lead\b", "Data/Analytics Leadership"),
    (r"product analy|analytics engineer|growth analy", "Product Analytics"),
]


def classify_role_family(title: str) -> str:
    if not isinstance(title, str) or not title.strip():
        return "Other"
    t = title.lower()
    for pattern, family in ROLE_FAMILY_RULES:
        if re.search(pattern, t):
            return family
    return "Other"


def clean_fact_salary_unified(df: pd.DataFrame) -> pd.DataFrame:
    log.info("Cleaning fact_salary_unified (canonical fact source)")
    df = df.copy()

    # --- Standardize dtypes ---
    df["work_year"] = pd.to_numeric(df["work_year"], errors="coerce")
    # Missing work_year: impute with dataset mode (documented assumption)
    mode_year = df["work_year"].mode(dropna=True)[0]
    n_missing_year = df["work_year"].isnull().sum()
    df["work_year"] = df["work_year"].fillna(mode_year).astype(int)
    log.info(f"Imputed {n_missing_year} missing work_year values with mode={int(mode_year)}")

    # --- job_title_raw nulls -> 'Unspecified' ---
    n_missing_title = df["job_title_raw"].isnull().sum()
    df["job_title_raw"] = df["job_title_raw"].fillna("Unspecified")
    log.info(f"Filled {n_missing_title} missing job_title_raw with 'Unspecified'")

    # --- Backfill role_family for 'Other' using rule-based classifier ---
    other_mask = df["role_family"].eq("Other")
    reclassified = df.loc[other_mask, "job_title_raw"].apply(classify_role_family)
    n_reclassified = (reclassified != "Other").sum()
    df.loc[other_mask, "role_family"] = reclassified
    log.info(f"Reclassified {n_reclassified} of {other_mask.sum()} 'Other' role_family rows")

    # --- remote_ratio / company_size nulls ---
    # These are null specifically for India rows without posted remote data.
    df["remote_ratio"] = df["remote_ratio"].fillna(-1)  # -1 = unknown, not 0%
    df["company_size"] = df["company_size"].fillna("Unknown")

    # --- Derive remote_status from remote_ratio (business-friendly label) ---
    def remote_status(r):
        if r == -1:
            return "Unknown"
        if r == 0:
            return "On-site"
        if r == 100:
            return "Remote"
        return "Hybrid"
    df["remote_status"] = df["remote_ratio"].apply(remote_status)

    # --- experience_level: normalize 'Unknown' ---
    df["experience_level"] = df["experience_level"].replace({"Unknown": np.nan})

    # --- Outlier flag (NOT dropped -- flagged, so analysts can choose) ---
    low, high = df["salary_usd"].quantile([0.01, 0.99])
    df["is_salary_outlier"] = ~df["salary_usd"].between(low, high)
    log.info(f"Flagged {df['is_salary_outlier'].sum()} salary outliers (outside 1st-99th pct: "
              f"${low:,.0f}-${high:,.0f}), kept in dataset with flag")

    # --- Country label cleanup ---
    df["country"] = df["country"].str.strip().str.upper()
    df["city"] = df["city"].fillna("Unspecified").str.strip()

    # --- Dedup exact duplicates on business key ---
    biz_key = ["job_title_raw", "country", "city", "experience_level",
               "work_year", "salary_usd", "data_source"]
    n_before = len(df)
    df = df.drop_duplicates(subset=biz_key, keep="first")
    log.info(f"Dropped {n_before - len(df)} exact duplicate rows on business key")

    return df


def validate_staging(df: pd.DataFrame) -> ValidationReport:
    report = ValidationReport(source_name="stg_salary_fact", row_count=len(df))
    report.add(check_no_negative_salary(df, "salary_usd"))
    report.add(check_salary_range(df, "salary_usd", low=1000, high=1_500_000))
    report.add(check_required_not_null(
        df, ["job_title_raw", "role_family", "country", "salary_usd"]))
    report.add(check_valid_categorical(
        df, "remote_status", {"On-site", "Remote", "Hybrid", "Unknown"}))
    return report


def main():
    log.info("=== CLEANING LAYER started ===")
    raw = pd.read_csv(RAW_DIR / "fact_salary_unified.csv")
    staged = clean_fact_salary_unified(raw)

    report = validate_staging(staged)
    (QUALITY_DIR / "stg_salary_fact_validation.md").write_text(report.to_markdown())
    if report.critical_failures:
        log.error(f"STAGING VALIDATION FAILED: {[r.check_name for r in report.critical_failures]}")
        raise SystemExit(1)
    log.info("Staging validation PASSED (no critical failures)")

    out_csv = STAGING_DIR / "stg_salary_fact.csv"
    staged.to_csv(out_csv, index=False)
    try:
        staged.to_parquet(STAGING_DIR / "stg_salary_fact.parquet", index=False)
    except Exception as e:
        log.warning(f"Parquet write skipped ({e}); CSV is authoritative for now")

    log.info(f"Wrote staging fact table: {out_csv} ({len(staged):,} rows x {staged.shape[1]} cols)")
    log.info("=== CLEANING LAYER complete ===")
    return staged


if __name__ == "__main__":
    main()
