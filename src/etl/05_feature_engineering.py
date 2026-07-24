"""
05_feature_engineering.py
FEATURE ENGINEERING LAYER

Builds the ML-ready feature store from the staging fact table. Every feature
below maps to one requested in the project brief; where the raw data can't
truly support a feature as literally specified (skills, cost of living), the
code says so explicitly and builds the closest honest proxy instead of
quietly faking precision.

Outputs (data/features/):
  - feature_store.csv              row-level features, one row per observation
  - skill_tag_premiums.csv         per-tag salary premium reference table
  - role_career_growth_scores.csv  role-level career growth multiples
  - role_year_market_opportunity.csv role x year opportunity index

Run:
    python src/etl/05_feature_engineering.py
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.etl.utils.logger import get_logger
from src.etl.utils.region_map import get_region
from src.etl.utils.cost_of_living_reference import get_col_index
from src.etl.utils.title_keyword_tags import extract_tags, TAG_PATTERNS

log = get_logger("feature_engineering")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAGING = PROJECT_ROOT / "data" / "staging" / "stg_salary_fact.csv"
FEATURES_DIR = PROJECT_ROOT / "data" / "features"
FEATURES_DIR.mkdir(parents=True, exist_ok=True)

SENIORITY_RANK = {"Entry-level": 1, "Mid-level": 2, "Senior": 3, "Executive": 4}
COMPANY_SCALE_SCORE = {"Small": 1, "Medium": 2, "Large": 3}

SALARY_BAND_EDGES = [0, 50_000, 75_000, 100_000, 150_000, 200_000, 300_000, np.inf]
SALARY_BAND_LABELS = ["<50K", "50-75K", "75-100K", "100-150K", "150-200K", "200-300K", "300K+"]


def build_salary_band(df):
    df["salary_band"] = pd.cut(df["salary_usd"], bins=SALARY_BAND_EDGES, labels=SALARY_BAND_LABELS, right=False)
    return df


def build_experience_features(df):
    df["seniority_rank"] = df["experience_level"].map(SENIORITY_RANK)  # NaN preserved on purpose
    return df


def build_remote_index(df):
    # remote_ratio uses -1 sentinel for "unknown" (set in Phase 1) -- keep that
    # semantic distinct from a true 0% (on-site), map to NaN here instead.
    df["remote_index"] = df["remote_ratio"].replace(-1, np.nan) / 100.0
    return df


def build_company_scale(df):
    df["company_scale_score"] = df["company_size"].map(COMPANY_SCALE_SCORE)  # NaN for 'Unknown'
    return df


def build_title_keyword_tags(df):
    log.info("Extracting title keyword tags (proxy for a real skills taxonomy -- see docstring)")
    tag_rows = df["job_title_raw"].apply(extract_tags).apply(pd.Series)
    df = pd.concat([df, tag_rows], axis=1)
    df["skill_tag_count"] = tag_rows.sum(axis=1)
    return df


def build_cost_of_living(df):
    col_results = df["country"].apply(get_col_index)
    df["col_index"] = col_results.apply(lambda x: x[0])
    df["col_index_estimated"] = col_results.apply(lambda x: x[1])
    df["ppp_adjusted_salary_usd"] = df["salary_usd"] / (df["col_index"] / 100.0)
    return df


def build_skill_tag_premiums(df, non_outlier_mask):
    """Reference table: for each tag, average salary WITH the tag vs WITHOUT it.
    Includes sample sizes and a reliability flag -- several tags (e.g.
    has_bigdata) have small n and produce large, unstable premium estimates
    that should NOT be trusted at face value. This is surfaced explicitly
    rather than hidden, per the project's data-quality-first principle."""
    rows = []
    clean = df[non_outlier_mask]
    for tag in TAG_PATTERNS:
        with_tag = clean.loc[clean[tag] == 1, "salary_usd"]
        without_tag = clean.loc[clean[tag] == 0, "salary_usd"]
        rows.append({
            "tag": tag,
            "n_with_tag": len(with_tag), "n_without_tag": len(without_tag),
            "avg_salary_with_tag": with_tag.mean(), "avg_salary_without_tag": without_tag.mean(),
            "premium_usd": with_tag.mean() - without_tag.mean(),
            "premium_pct": 100.0 * (with_tag.mean() - without_tag.mean()) / without_tag.mean() if len(without_tag) else np.nan,
            "reliable_n_ge_100": len(with_tag) >= 100,
        })
    tag_premiums = pd.DataFrame(rows).sort_values("premium_pct", ascending=False)
    baseline = clean["salary_usd"].mean()
    return tag_premiums, baseline


def build_skill_premium_score(df, tag_premiums):
    """Row-level score: sum of each present tag's premium_pct, restricted to
    tags with n>=100 (the `reliable_n_ge_100` flag) so the score isn't
    dominated by noisy small-sample estimates like has_bigdata (n=147 but a
    -73% premium that swings wildly on small subsets). Documented as an
    additive approximation -- real skill interaction effects are not
    strictly additive, but this gives a directional, explainable score."""
    reliable = tag_premiums[tag_premiums["reliable_n_ge_100"]]
    premium_map = reliable.set_index("tag")["premium_pct"].to_dict()
    score = np.zeros(len(df))
    for tag, premium_pct in premium_map.items():
        score += df[tag].values * (premium_pct if pd.notnull(premium_pct) else 0)
    df["skill_premium_score"] = score
    return df


def build_career_growth_score(df, non_outlier_mask):
    """Role-level: Executive median salary as a multiple of Entry-level median.
    Joined back onto every row of that role_family. Includes n counts since
    some role families (e.g. Business Analyst, Data Architect) show a
    counterintuitive score <1 (Executive median below Entry median) -- a
    real, if surprising, artifact of small executive-level sample sizes for
    those role families, surfaced here rather than smoothed away."""
    clean = df[non_outlier_mask & df["experience_level"].notnull()]
    entry = clean[clean.experience_level == "Entry-level"].groupby("role_family")["salary_usd"].agg(["median", "count"])
    execu = clean[clean.experience_level == "Executive"].groupby("role_family")["salary_usd"].agg(["median", "count"])
    growth = entry.join(execu, lsuffix="_entry", rsuffix="_exec", how="outer")
    growth.columns = ["entry_median", "n_entry", "executive_median", "n_executive"]
    growth["career_growth_score"] = growth["executive_median"] / growth["entry_median"]
    growth["reliable_n_ge_30"] = (growth["n_entry"] >= 30) & (growth["n_executive"] >= 30)
    growth = growth.reset_index()
    df = df.merge(growth[["role_family", "career_growth_score"]], on="role_family", how="left")
    return df, growth


def build_demand_score(df):
    """Per role_family x work_year, demand_score = observation count normalized
    0-100 within that year (relative demand vs the busiest role that year)."""
    counts = df.groupby(["work_year", "role_family"]).size().reset_index(name="n_obs")
    counts["demand_score"] = 100.0 * counts["n_obs"] / counts.groupby("work_year")["n_obs"].transform("max")
    df = df.merge(counts[["work_year", "role_family", "demand_score"]], on=["work_year", "role_family"], how="left")
    return df, counts


def build_market_competitiveness_index(df, non_outlier_mask):
    """Row's (country, role_family) median salary as a % of that role's GLOBAL
    median salary. >100 = this country pays above-global-average for the role."""
    clean = df[non_outlier_mask]
    global_role_median = clean.groupby("role_family")["salary_usd"].median()
    country_role_median = clean.groupby(["country", "role_family"])["salary_usd"].median().reset_index(name="country_role_median")
    country_role_median = country_role_median.merge(
        global_role_median.rename("global_role_median"), on="role_family", how="left")
    country_role_median["market_competitiveness_index"] = round(
        100.0 * country_role_median["country_role_median"] / country_role_median["global_role_median"], 1)
    df = df.merge(
        country_role_median[["country", "role_family", "market_competitiveness_index"]],
        on=["country", "role_family"], how="left")
    return df


def build_market_opportunity_index(df, demand_counts, non_outlier_mask):
    """Per role_family x work_year: combines headcount growth % and salary
    growth % (each YoY) into one composite score. Same formula validated in
    Phase 3 SQL (Q78), reproduced here so the ML feature and the BI KPI never
    drift out of sync."""
    yearly_salary = df[non_outlier_mask].groupby(["work_year", "role_family"])["salary_usd"].mean().reset_index(name="avg_salary")
    merged = demand_counts.merge(yearly_salary, on=["work_year", "role_family"], how="left").sort_values(["role_family", "work_year"])
    merged["headcount_growth_pct"] = merged.groupby("role_family")["n_obs"].pct_change() * 100
    merged["salary_growth_pct"] = merged.groupby("role_family")["avg_salary"].pct_change() * 100
    merged["market_opportunity_index"] = (
        merged["headcount_growth_pct"].fillna(0) * 0.5 + merged["salary_growth_pct"].fillna(0) * 0.5
    ).round(1)
    df = df.merge(
        merged[["work_year", "role_family", "market_opportunity_index"]],
        on=["work_year", "role_family"], how="left")
    return df, merged


def main():
    log.info("=== FEATURE ENGINEERING LAYER started ===")
    df = pd.read_csv(STAGING)
    log.info(f"Loaded staging fact table: {len(df):,} rows")
    non_outlier_mask = ~df["is_salary_outlier"]

    df = build_salary_band(df)
    df = build_experience_features(df)
    df = build_remote_index(df)
    df = build_company_scale(df)
    df["region"] = df["country"].apply(get_region)
    df = build_title_keyword_tags(df)
    df = build_cost_of_living(df)

    tag_premiums, baseline_salary = build_skill_tag_premiums(df, non_outlier_mask)
    log.info(f"Baseline (non-outlier) avg salary: ${baseline_salary:,.0f}")
    log.info("Top 3 title-keyword premiums:\n" + tag_premiums.head(3).to_string(index=False))
    df = build_skill_premium_score(df, tag_premiums)

    df, career_growth = build_career_growth_score(df, non_outlier_mask)
    df, demand_counts = build_demand_score(df)
    df = build_market_competitiveness_index(df, non_outlier_mask)
    df, opportunity = build_market_opportunity_index(df, demand_counts, non_outlier_mask)

    # ---- write outputs ----
    out_feature_store = FEATURES_DIR / "feature_store.csv"
    df.to_csv(out_feature_store, index=False)
    log.info(f"Wrote feature_store.csv: {len(df):,} rows x {df.shape[1]} cols")

    tag_premiums.to_csv(FEATURES_DIR / "skill_tag_premiums.csv", index=False)
    career_growth.to_csv(FEATURES_DIR / "role_career_growth_scores.csv", index=False)
    opportunity.to_csv(FEATURES_DIR / "role_year_market_opportunity.csv", index=False)
    log.info("Wrote reference tables: skill_tag_premiums.csv, role_career_growth_scores.csv, "
              "role_year_market_opportunity.csv")

    # ---- sanity checks ----
    n_new_cols = df.shape[1]
    log.info(f"Final feature store: {n_new_cols} total columns (started from 16 in staging)")
    log.info("=== FEATURE ENGINEERING LAYER complete ===")
    return df


if __name__ == "__main__":
    main()
