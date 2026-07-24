"""
01_ingest_raw.py
RAW LAYER
Reads the two source extracts exactly as delivered, with zero transformation,
runs structural validation, and writes a profiling / data-quality report.

Design principle: the raw layer is immutable and "dumb". We never fix data
here -- we only observe and record what we received, so that any bug found
downstream can always be traced back to a known-good raw snapshot.

Run:
    python src/etl/01_ingest_raw.py
"""

import sys
from pathlib import Path
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.etl.utils.logger import get_logger
from src.etl.utils.validation import (
    ValidationReport, check_required_not_null, check_duplicates,
)

log = get_logger("ingest_raw")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
QUALITY_DIR = PROJECT_ROOT / "data" / "quality_reports"
QUALITY_DIR.mkdir(parents=True, exist_ok=True)

SOURCES = {
    "fact_salary_unified": RAW_DIR / "fact_salary_unified.csv",
    "salaries_clean": RAW_DIR / "salaries_clean.csv",
}


def profile_source(name: str, path: Path) -> pd.DataFrame:
    log.info(f"Ingesting raw source: {name} <- {path.name}")
    df = pd.read_csv(path)
    log.info(f"{name}: {df.shape[0]:,} rows x {df.shape[1]} cols")

    report = ValidationReport(source_name=name, row_count=len(df))
    id_col = "record_id" if "record_id" in df.columns else df.columns[0]
    report.add(check_duplicates(df, subset=[id_col]))

    # Required columns per known source schema
    required = {
        "fact_salary_unified": ["job_title_raw", "country", "salary_usd", "experience_level"],
        "salaries_clean": ["job_title", "salary_in_usd", "experience_level", "company_location"],
    }[name]
    report.add(check_required_not_null(df, [c for c in required if c in df.columns]))

    out_path = QUALITY_DIR / f"{name}_profile.md"
    md_lines = [report.to_markdown(), "", "## Column dtypes", "```", str(df.dtypes), "```",
                "", "## Null counts", "```", str(df.isnull().sum()), "```"]
    out_path.write_text("\n".join(md_lines))
    log.info(f"Wrote profiling report -> {out_path}")

    if report.critical_failures:
        log.warning(f"{name}: {len(report.critical_failures)} CRITICAL validation issue(s) found")
    else:
        log.info(f"{name}: no critical validation issues")

    return df


def main():
    log.info("=== RAW LAYER: ingestion + profiling started ===")
    frames = {}
    for name, path in SOURCES.items():
        if not path.exists():
            log.error(f"Missing raw file: {path}")
            continue
        frames[name] = profile_source(name, path)
    log.info("=== RAW LAYER: complete ===")
    return frames


if __name__ == "__main__":
    main()
