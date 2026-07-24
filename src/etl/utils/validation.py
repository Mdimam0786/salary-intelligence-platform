"""
validation.py
Data quality validation framework.

Interview talking point:
Rather than validating ad-hoc inside notebooks, we centralize data quality
rules here so the SAME rules run in local dev, CI, and (conceptually) in a
scheduled production pipeline. Each check returns a structured result so we
can build a Data Quality Dashboard (Power BI page 14) directly from this
output instead of re-deriving it.
"""

from dataclasses import dataclass, field
from typing import Callable
import pandas as pd


@dataclass
class CheckResult:
    check_name: str
    passed: bool
    detail: str
    severity: str = "warning"  # "warning" | "critical"


@dataclass
class ValidationReport:
    source_name: str
    row_count: int
    results: list = field(default_factory=list)

    def add(self, result: CheckResult):
        self.results.append(result)

    @property
    def critical_failures(self):
        return [r for r in self.results if r.severity == "critical" and not r.passed]

    def to_markdown(self) -> str:
        lines = [f"# Data Quality Report - {self.source_name}",
                 f"Row count: {self.row_count}", ""]
        for r in self.results:
            status = "PASS" if r.passed else "FAIL"
            lines.append(f"- [{status}] ({r.severity}) **{r.check_name}** - {r.detail}")
        return "\n".join(lines)


def check_no_negative_salary(df: pd.DataFrame, col: str) -> CheckResult:
    n_bad = (df[col] < 0).sum()
    return CheckResult(
        "no_negative_salary", n_bad == 0,
        f"{n_bad} rows with negative {col}", severity="critical",
    )


def check_salary_range(df: pd.DataFrame, col: str, low=1000, high=2_000_000) -> CheckResult:
    n_bad = ((df[col] < low) | (df[col] > high)).sum()
    return CheckResult(
        "salary_within_plausible_range", n_bad == 0,
        f"{n_bad} rows outside [{low}, {high}] {col} - flagged as outliers, not dropped",
    )


def check_required_not_null(df: pd.DataFrame, cols: list) -> CheckResult:
    null_counts = {c: int(df[c].isnull().sum()) for c in cols}
    n_bad = sum(null_counts.values())
    return CheckResult(
        "required_fields_not_null", n_bad == 0,
        f"Null counts: {null_counts}", severity="critical" if n_bad > 0 else "warning",
    )


def check_valid_categorical(df: pd.DataFrame, col: str, allowed: set) -> CheckResult:
    bad_values = set(df[col].dropna().unique()) - allowed
    return CheckResult(
        f"valid_categorical_{col}", len(bad_values) == 0,
        f"Unexpected values: {bad_values}" if bad_values else "All values in allowed set",
    )


def check_duplicates(df: pd.DataFrame, subset: list) -> CheckResult:
    n_dupes = df.duplicated(subset=subset).sum()
    return CheckResult(
        "no_exact_duplicates", n_dupes == 0,
        f"{n_dupes} duplicate rows on {subset}",
    )
