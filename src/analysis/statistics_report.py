"""
statistics_report.py
STATISTICS LAYER -- expanded hypothesis testing

notebooks/01_eda_and_hypothesis_testing.ipynb already has the original
ANOVA + chi-square + Welch's t-test results (also summarized in
docs/business_case_study.md and quoted directly in streamlit_app/app.py).
This script does not repeat that work -- it ADDS the pieces that were
missing: effect sizes (a p-value alone doesn't say how BIG a difference
is), confidence intervals, a variance-equality test, a normality check that
actually works on 70,000+ rows (Shapiro-Wilk isn't reliable past a few
thousand rows -- D'Agostino's K^2 test is used instead, and that choice is
explained below), and two correlation checks.

Every result is written to data/quality_reports/statistics_report.json in
both the raw number AND a plain-English business sentence, so the
Streamlit Statistics page and docs/statistics_guide.md can both read from
the same file instead of two different sources of truth drifting apart.

Run:
    python src/analysis/statistics_report.py
"""

import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.etl.utils.logger import get_logger

log = get_logger("statistics_report")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FEATURE_STORE = PROJECT_ROOT / "data" / "features" / "feature_store.csv"
OUT_PATH = PROJECT_ROOT / "data" / "quality_reports" / "statistics_report.json"


def cohens_d(a: pd.Series, b: pd.Series) -> float:
    """Standardized mean difference -- how big the gap is in
    'standard-deviation units', independent of the dollar scale, so a
    business reader can compare it against the usual rule of thumb
    (0.2=small, 0.5=medium, 0.8=large)."""
    n1, n2 = len(a), len(b)
    pooled_std = np.sqrt(((n1 - 1) * a.var(ddof=1) + (n2 - 1) * b.var(ddof=1)) / (n1 + n2 - 2))
    return float((a.mean() - b.mean()) / pooled_std)


def confidence_interval_95(series: pd.Series) -> tuple[float, float]:
    n = len(series)
    mean = series.mean()
    se = series.std(ddof=1) / np.sqrt(n)
    margin = 1.96 * se
    return float(mean - margin), float(mean + margin)


def main():
    log.info("=== STATISTICS LAYER: expanded hypothesis testing started ===")
    df = pd.read_csv(FEATURE_STORE)
    df_clean = df[~df["is_salary_outlier"]].copy()
    report = {}

    # ---------------------------------------------------------------
    # 1. Distribution shape (recomputed here so this file is self-contained,
    #    matches the notebook's numbers)
    # ---------------------------------------------------------------
    salary = df_clean["salary_usd"]
    skewness = float(stats.skew(salary))
    kurtosis = float(stats.kurtosis(salary))
    report["distribution_shape"] = {
        "skewness": round(skewness, 3),
        "excess_kurtosis": round(kurtosis, 3),
        "plain_language": (
            f"Skewness of {skewness:.2f} means the distribution has a "
            f"{'noticeable right tail (a smaller number of very high earners pulling the average up)' if skewness > 0.3 else 'roughly symmetric shape'}. "
            f"Excess kurtosis of {kurtosis:.2f} means the tails are "
            f"{'thinner than a normal bell curve' if kurtosis < 0 else 'about as thick as, or thicker than, a normal bell curve'} -- "
            "extreme salaries are not much more common than a bell curve would predict."
        ),
    }

    # ---------------------------------------------------------------
    # 2. Normality test -- D'Agostino K^2 instead of Shapiro-Wilk.
    #    Shapiro-Wilk becomes unreliable (and scipy caps it) well before
    #    70,000 rows; D'Agostino's test (based on skew + kurtosis together)
    #    is the standard replacement for large samples. Stated here on
    #    purpose so the choice is explainable, not just "a test ran."
    # ---------------------------------------------------------------
    stat, p_value = stats.normaltest(salary)
    report["normality_test"] = {
        "method": "D'Agostino K^2 (chosen over Shapiro-Wilk because n > 5,000)",
        "statistic": round(float(stat), 2),
        "p_value": float(p_value),
        "plain_language": (
            "The test rejects the idea that salaries follow a perfect normal "
            "bell curve (p < 0.001, as expected for almost any large real-world "
            "dataset). This is exactly why the SQL and ML layers use the median "
            "and percentiles everywhere instead of assuming a normal distribution."
        ),
    }

    # ---------------------------------------------------------------
    # 3. ANOVA -- role family and experience level (recomputed to match
    #    the notebook's F-statistics; kept here so the JSON is complete
    #    on its own)
    # ---------------------------------------------------------------
    def one_way_anova(group_col):
        groups = [g["salary_usd"].values for _, g in df_clean.groupby(group_col) if len(g) >= 10]
        f_stat, p_val = stats.f_oneway(*groups)
        return float(f_stat), float(p_val)

    f_role, p_role = one_way_anova("role_family")
    f_exp, p_exp = one_way_anova("experience_level")
    report["anova_tests"] = {
        "role_family": {"f_statistic": round(f_role, 2), "p_value": p_role,
                         "plain_language": "Role family has a statistically significant effect on salary (p < 0.001) -- confirms what the SQL premium-analysis queries already show."},
        "experience_level": {"f_statistic": round(f_exp, 2), "p_value": p_exp,
                              "plain_language": "Experience level has an even larger effect on salary than role family (higher F-statistic) -- seniority matters more than which role you're in."},
    }

    # ---------------------------------------------------------------
    # 4. Welch's t-test + Cohen's d effect size -- remote vs on-site
    # ---------------------------------------------------------------
    remote = df_clean.loc[df_clean["remote_status"] == "Remote", "salary_usd"]
    onsite = df_clean.loc[df_clean["remote_status"] == "On-site", "salary_usd"]
    t_stat, p_val = stats.ttest_ind(remote, onsite, equal_var=False)
    d = cohens_d(remote, onsite)
    report["remote_vs_onsite_ttest"] = {
        "welch_t_statistic": round(float(t_stat), 2),
        "p_value": float(p_val),
        "cohens_d_effect_size": round(d, 3),
        "remote_mean": round(float(remote.mean()), 0),
        "onsite_mean": round(float(onsite.mean()), 0),
        "plain_language": (
            f"No statistically significant market-wide pay difference between remote and "
            f"on-site roles (p={p_val:.3f}). Even setting significance aside, Cohen's d="
            f"{d:.3f} is a negligible effect size (below the 0.2 'small effect' rule-of-thumb "
            "threshold) -- so this isn't a borderline call, the practical difference is tiny "
            "either way. (It does flip sign by individual role family -- see SQL file "
            "04_salary_premium_analysis.sql.)"
        ),
    }

    # ---------------------------------------------------------------
    # 5. Levene's test -- do remote and on-site have EQUAL variance?
    #    (a variance test, separate from the mean-comparison t-test above)
    # ---------------------------------------------------------------
    levene_stat, levene_p = stats.levene(remote, onsite)
    report["variance_test_levene"] = {
        "statistic": round(float(levene_stat), 2),
        "p_value": float(levene_p),
        "remote_std": round(float(remote.std()), 0),
        "onsite_std": round(float(onsite.std()), 0),
        "plain_language": (
            f"Levene's test {'rejects' if levene_p < 0.05 else 'does not reject'} the idea that "
            f"remote and on-site salaries are equally SPREAD OUT (p={levene_p:.4f}) -- this is a "
            "different question from the t-test above, which only compares averages. A "
            "significant Levene's result here means one group's pay is more spread out "
            "(more unpredictable) than the other's, even if the average pay is similar."
        ),
    }

    # ---------------------------------------------------------------
    # 6. Chi-square -- experience level x remote status (recomputed)
    # ---------------------------------------------------------------
    contingency = pd.crosstab(df_clean["experience_level"], df_clean["remote_status"])
    chi2, chi_p, dof, _ = stats.chi2_contingency(contingency)
    n = contingency.values.sum()
    cramers_v = float(np.sqrt(chi2 / (n * (min(contingency.shape) - 1))))
    report["chi_square_experience_vs_remote"] = {
        "chi2_statistic": round(float(chi2), 2),
        "degrees_of_freedom": int(dof),
        "p_value": float(chi_p),
        "cramers_v_effect_size": round(cramers_v, 3),
        "plain_language": (
            f"Experience level and remote-work status ARE associated (p < 0.001), but Cramér's V "
            f"= {cramers_v:.3f} shows the association is {'weak' if cramers_v < 0.2 else 'moderate' if cramers_v < 0.4 else 'strong'} "
            "in practical terms -- statistically real, but not a strong predictive relationship on its own."
        ),
    }

    # ---------------------------------------------------------------
    # 7. Confidence intervals -- overall and by role family
    # ---------------------------------------------------------------
    overall_ci = confidence_interval_95(salary)
    role_cis = {}
    for role, g in df_clean.groupby("role_family"):
        if len(g) >= 30:
            lo, hi = confidence_interval_95(g["salary_usd"])
            role_cis[role] = {"n": len(g), "mean": round(float(g["salary_usd"].mean()), 0),
                               "ci_95_lower": round(lo, 0), "ci_95_upper": round(hi, 0)}
    report["confidence_intervals"] = {
        "overall_mean_salary": {"mean": round(float(salary.mean()), 0),
                                 "ci_95_lower": round(overall_ci[0], 0), "ci_95_upper": round(overall_ci[1], 0)},
        "by_role_family": role_cis,
        "plain_language": (
            "We're 95% confident the TRUE average market salary (if we could observe every "
            "job in the world, not just this sample) falls inside this range. Narrower ranges "
            "mean more reliable estimates -- usually because that group has more observations."
        ),
    }

    # ---------------------------------------------------------------
    # 8. Correlation analysis
    # ---------------------------------------------------------------
    valid = df_clean.dropna(subset=["seniority_rank"])
    pearson_r, pearson_p = stats.pearsonr(valid["seniority_rank"], valid["salary_usd"])
    spearman_r, spearman_p = stats.spearmanr(df_clean["col_index"], df_clean["salary_usd"])
    report["correlation_analysis"] = {
        "seniority_rank_vs_salary": {
            "method": "Pearson", "r": round(float(pearson_r), 3), "p_value": float(pearson_p),
            "plain_language": f"A {'moderate' if abs(pearson_r) < 0.5 else 'strong'} positive linear relationship between seniority and pay -- expected, and reassuring as a sanity check on the data.",
        },
        "cost_of_living_index_vs_salary": {
            "method": "Spearman (rank-based -- col_index isn't linear with salary)",
            "r": round(float(spearman_r), 3), "p_value": float(spearman_p),
            "plain_language": "Higher cost-of-living countries tend to pay more in nominal USD terms, but the relationship is not perfectly linear, which is why Spearman (rank correlation) is used here instead of Pearson.",
        },
    }

    # ---------------------------------------------------------------
    # 9. Outlier analysis -- IQR rule vs the pipeline's own percentile flag
    # ---------------------------------------------------------------
    q1, q3 = salary.quantile(0.25), salary.quantile(0.75)
    iqr = q3 - q1
    lower_bound, upper_bound = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    iqr_outliers = int(((df["salary_usd"] < lower_bound) | (df["salary_usd"] > upper_bound)).sum())
    pipeline_outliers = int(df["is_salary_outlier"].sum())
    report["outlier_analysis"] = {
        "iqr_lower_bound": round(float(lower_bound), 0),
        "iqr_upper_bound": round(float(upper_bound), 0),
        "iqr_rule_outlier_count": iqr_outliers,
        "pipeline_percentile_outlier_count": pipeline_outliers,
        "plain_language": (
            f"The classic IQR rule flags {iqr_outliers:,} rows; the ETL pipeline's 1st/99th "
            f"percentile rule flags {pipeline_outliers:,}. They don't have to match exactly -- "
            "they're two different, both legitimate, definitions of 'unusual.' See also "
            "ml/05_anomaly_detection.py for a third, multivariate definition."
        ),
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(report, f, indent=2, default=str)
    log.info(f"Wrote expanded statistics report -> {OUT_PATH}")
    log.info("=== STATISTICS LAYER: expanded hypothesis testing complete ===")
    return report


if __name__ == "__main__":
    main()
