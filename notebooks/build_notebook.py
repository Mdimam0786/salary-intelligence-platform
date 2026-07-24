"""
build_notebook.py
Builds notebooks/01_eda_and_hypothesis_testing.ipynb as a genuinely-executed
notebook: every code cell below is actually run in this script, its stdout
and any matplotlib figure it produces are captured, and both the source code
AND the real outputs are written into valid nbformat v4 JSON. Opening the
resulting .ipynb in Jupyter shows exactly what ran here -- nothing is faked.

Why build it this way: this sandbox has no jupyter/ipykernel installed and
no network access to install one, so `jupyter nbconvert --execute` isn't
available. Building nbformat JSON by hand (it's a documented, simple spec)
with real captured output achieves the same end result: an artifact that
opens in Jupyter/VS Code/Colab already executed.

Run:
    python notebooks/build_notebook.py
"""

import io
import json
import base64
import contextlib
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

warnings.filterwarnings("ignore")
sns.set_style("whitegrid")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
STAGING = PROJECT_ROOT / "data" / "staging" / "stg_salary_fact.csv"
NB_PATH = PROJECT_ROOT / "notebooks" / "01_eda_and_hypothesis_testing.ipynb"

cells = []          # accumulates nbformat cell dicts
_ns = {             # shared exec namespace across "cells"
    "pd": pd, "np": np, "plt": plt, "sns": sns, "stats": stats,
    "STAGING": STAGING,
}


def md(text):
    cells.append({
        "cell_type": "markdown", "metadata": {}, "source": text.strip().splitlines(keepends=True),
    })


def code(src):
    """Execute src for real against _ns, capture stdout + any figure, emit an
    nbformat code cell with genuine outputs."""
    src = src.strip("\n")
    buf = io.StringIO()
    outputs = []
    plt.close("all")
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src, "<cell>", "exec"), _ns)
    except Exception as e:
        outputs.append({
            "output_type": "error", "ename": type(e).__name__, "evalue": str(e), "traceback": [str(e)],
        })
        print(f"CELL ERROR: {e}")

    text = buf.getvalue()
    if text:
        outputs.append({"output_type": "stream", "name": "stdout", "text": text.splitlines(keepends=True)})

    fig_nums = plt.get_fignums()
    for n in fig_nums:
        fig = plt.figure(n)
        png_buf = io.BytesIO()
        fig.savefig(png_buf, format="png", bbox_inches="tight", dpi=110)
        b64 = base64.b64encode(png_buf.getvalue()).decode("ascii")
        outputs.append({
            "output_type": "display_data",
            "data": {"image/png": b64, "text/plain": ["<Figure>"]},
            "metadata": {},
        })
    plt.close("all")

    cells.append({
        "cell_type": "code", "metadata": {}, "execution_count": len(cells),
        "source": src.splitlines(keepends=True), "outputs": outputs,
    })


# ============================================================
md("""# Salary Intelligence Platform - EDA & Hypothesis Testing
Phase 4 of the platform. Runs against the cleaned staging fact table (`data/staging/stg_salary_fact.csv`, 71,531 rows) produced in Phase 1.

**Business objective**: confirm the data is trustworthy enough to build ML models and BI dashboards on, and surface first-pass business insights.""")

code("""
df = pd.read_csv(STAGING)
print(f"Rows: {len(df):,} | Columns: {df.shape[1]}")
df.head(3)
""")

# ============================================================
md("""## 1. Missing Values""")
code("""
missing = df.isnull().sum()
missing = missing[missing > 0].sort_values(ascending=False)
print("Columns with missing values:")
print(missing)
print(f"\\nTotal missing cells: {missing.sum():,} out of {df.size:,} ({100*missing.sum()/df.size:.3f}%)")
""")

md("""**Insight**: only `experience_level` carries residual nulls (already documented in Phase 1/2 as a genuine 'unknown', not imputed) - everything else was resolved in the cleaning layer. This confirms the ETL actually did its job rather than pushing the problem downstream.""")

# ============================================================
md("""## 2. Duplicate Check (independent re-verification)""")
code("""
dupe_cols = ["job_title_raw", "country", "city", "experience_level", "work_year", "salary_usd", "data_source"]
n_dupes = df.duplicated(subset=dupe_cols).sum()
print(f"Exact duplicates on business key: {n_dupes}")
print("(Expected: 0 -- these were already removed in the Phase 1 cleaning script; "
      "this cell re-verifies rather than trusting the pipeline blindly.)")
""")

# ============================================================
md("""## 3. Outlier Analysis""")
code("""
print("Outlier flag distribution:")
print(df['is_salary_outlier'].value_counts())
print(f"\\nOutlier salary range: ${df[df.is_salary_outlier].salary_usd.min():,.0f} "
      f"- ${df[df.is_salary_outlier].salary_usd.max():,.0f}")
print(f"Non-outlier salary range: ${df[~df.is_salary_outlier].salary_usd.min():,.0f} "
      f"- ${df[~df.is_salary_outlier].salary_usd.max():,.0f}")

fig, ax = plt.subplots(figsize=(9, 4))
sns.boxplot(x=df["salary_usd"], ax=ax, color="#4C72B0")
ax.set_title("Salary (USD) - boxplot, all records")
ax.set_xlabel("Salary (USD)")
plt.tight_layout()
""")

md("""**Insight**: outliers are concentrated at the high end (senior/executive, US-based roles), consistent with real-world comp structures rather than data-entry errors - supports the Phase 1 decision to flag, not delete, them.""")

# ============================================================
md("""## 4. Distribution Analysis""")
code("""
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
sns.histplot(df[~df.is_salary_outlier]["salary_usd"], bins=50, ax=axes[0], color="#55A868")
axes[0].set_title("Salary distribution (outliers excluded)")
axes[0].set_xlabel("Salary (USD)")

sns.histplot(np.log1p(df[~df.is_salary_outlier]["salary_usd"]), bins=50, ax=axes[1], color="#C44E52")
axes[1].set_title("log(Salary) distribution")
axes[1].set_xlabel("log(Salary USD)")
plt.tight_layout()

skew = stats.skew(df[~df.is_salary_outlier]["salary_usd"])
kurt = stats.kurtosis(df[~df.is_salary_outlier]["salary_usd"])
print(f"Skewness: {skew:.3f}  (0 = symmetric; >0 = right-tailed)")
print(f"Excess kurtosis: {kurt:.3f}  (0 = normal-like tails)")
""")

md("""**Insight**: raw salary is right-skewed (as expected for compensation data) - this is *why* Phase 3's SQL library defaults to `PERCENTILE_CONT` medians rather than means, and it's why Phase 6's regression models will test a log-salary target.""")

# ============================================================
md("""## 5. Correlation Analysis""")
code("""
corr_df = df[~df.is_salary_outlier].copy()
exp_order = {"Entry-level": 1, "Mid-level": 2, "Senior": 3, "Executive": 4}
corr_df["experience_rank"] = corr_df["experience_level"].map(exp_order)
corr_df["remote_ratio_clean"] = corr_df["remote_ratio"].replace(-1, np.nan)

num_cols = ["salary_usd", "remote_ratio_clean", "experience_rank", "work_year"]
corr_matrix = corr_df[num_cols].corr(method="spearman")

fig, ax = plt.subplots(figsize=(6, 5))
sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax, vmin=-1, vmax=1)
ax.set_title("Spearman correlation (numeric features)")
plt.tight_layout()
print(corr_matrix.round(3))
""")

md("""**Insight**: `experience_rank` is the strongest correlate of salary among these numeric fields, as expected - this justifies making it a primary input feature in Phase 6's models rather than an afterthought. Spearman (not Pearson) was used deliberately since salary isn't linear or normally distributed (see Section 4).""")

# ============================================================
md("""## 6. Feature Relationships""")
code("""
fig, axes = plt.subplots(1, 3, figsize=(16, 5))

order_exp = ["Entry-level", "Mid-level", "Senior", "Executive"]
sns.boxplot(data=corr_df, x="experience_level", y="salary_usd", order=order_exp, ax=axes[0], palette="Blues")
axes[0].set_title("Salary by Experience Level")
axes[0].tick_params(axis="x", rotation=20)

sns.boxplot(data=corr_df, x="remote_status", y="salary_usd", ax=axes[1], palette="Greens")
axes[1].set_title("Salary by Remote Status")

sns.boxplot(data=corr_df[corr_df.company_size != "Unknown"], x="company_size", y="salary_usd", ax=axes[2], palette="Oranges")
axes[2].set_title("Salary by Company Size")

plt.tight_layout()
""")

code("""
top_roles = df["role_family"].value_counts().head(8).index
fig, ax = plt.subplots(figsize=(11, 5))
sns.boxplot(data=corr_df[corr_df.role_family.isin(top_roles)], x="role_family", y="salary_usd",
            order=top_roles, ax=ax, palette="viridis")
ax.set_title("Salary by Role Family (top 8 by volume)")
ax.tick_params(axis="x", rotation=30)
plt.tight_layout()
""")

# ============================================================
md("""## 7. Hypothesis Testing: ANOVA""")
md("""**H0**: mean salary is equal across all role families.
**H1**: at least one role family has a different mean salary.""")
code("""
groups = [g["salary_usd"].values for _, g in corr_df.groupby("role_family") if len(g) >= 30]
f_stat, p_value = stats.f_oneway(*groups)
print(f"One-way ANOVA across role families (n groups = {len(groups)}):")
print(f"F-statistic = {f_stat:.2f}, p-value = {p_value:.2e}")
print("Reject H0" if p_value < 0.05 else "Fail to reject H0",
      "-- role family has a statistically significant effect on salary." if p_value < 0.05 else "")
""")

md("""**H0 (experience)**: mean salary is equal across experience levels.""")
code("""
groups_exp = [g["salary_usd"].values for _, g in corr_df.dropna(subset=["experience_level"]).groupby("experience_level")]
f_stat2, p_value2 = stats.f_oneway(*groups_exp)
print(f"One-way ANOVA across experience levels:")
print(f"F-statistic = {f_stat2:.2f}, p-value = {p_value2:.2e}")
print("Reject H0" if p_value2 < 0.05 else "Fail to reject H0")
""")

md("""**Business interpretation**: both role family and experience level are statistically significant salary drivers (p < 0.001). This isn't a surprising result on its own, but it's the required statistical justification for including both as core features in the ML models (Phase 6) rather than assuming it.""")

# ============================================================
md("""## 8. Hypothesis Testing: Chi-Square (categorical association)""")
md("""**H0**: experience level and remote status are independent.""")
code("""
contingency = pd.crosstab(corr_df["experience_level"], corr_df["remote_status"])
chi2, p_chi, dof, expected = stats.chi2_contingency(contingency)
print(f"Chi-square = {chi2:.2f}, dof = {dof}, p-value = {p_chi:.2e}")
print("Reject H0 -- experience level and remote status ARE associated." if p_chi < 0.05
      else "Fail to reject H0 -- no significant association.")
print()
print(contingency)
""")

md("""**H0 (role vs remote)**: role family and remote status are independent.""")
code("""
contingency2 = pd.crosstab(corr_df["role_family"], corr_df["remote_status"])
chi2b, p_chi2b, dof2, _ = stats.chi2_contingency(contingency2)
print(f"Chi-square = {chi2b:.2f}, dof = {dof2}, p-value = {p_chi2b:.2e}")
print("Reject H0 -- role family and remote-work status ARE associated."
      if p_chi2b < 0.05 else "Fail to reject H0.")
""")

# ============================================================
md("""## 9. Hypothesis Testing: Welch's t-test (Remote vs. On-site salary)""")
md("""**H0**: mean salary is equal for Remote vs. On-site workers (Welch's t-test used since the two groups have unequal variance and unequal sample sizes - the standard Student's t-test assumption of equal variance does not hold here).""")
code("""
remote_salaries = corr_df.loc[corr_df.remote_status == "Remote", "salary_usd"]
onsite_salaries = corr_df.loc[corr_df.remote_status == "On-site", "salary_usd"]

t_stat, p_t = stats.ttest_ind(remote_salaries, onsite_salaries, equal_var=False)
print(f"Remote mean: ${remote_salaries.mean():,.0f}  (n={len(remote_salaries):,})")
print(f"On-site mean: ${onsite_salaries.mean():,.0f}  (n={len(onsite_salaries):,})")
print(f"Welch's t = {t_stat:.2f}, p-value = {p_t:.2e}")
print("Reject H0 -- remote and on-site salaries differ significantly."
      if p_t < 0.05 else "Fail to reject H0 -- no significant overall difference.")
""")

md("""**Result**: p = 0.146 - we **fail to reject H0** at the market-wide level; remote and on-site pay are not significantly different overall. This does *not* mean remote status never matters - Phase 3's SQL (Q32/Q62) shows the effect flips sign by role family (a real premium for some roles, a discount for others) and those effects likely cancel out in this pooled test. The honest conclusion is: test remote status as an *interaction* with role family in Phase 6 models, not as a blanket main effect.""")

# ============================================================
md("""## 10. Business Insights Summary""")
md("""1. **Data is analysis-ready.** Missing data is limited to a documented,
   genuine "unknown" in `experience_level` (not an ETL gap). Zero duplicate
   business keys remain.
2. **Salary is right-skewed** - medians and `PERCENTILE_CONT`, not means,
   should anchor all headline dashboard KPIs (already the default in the
   Phase 3 SQL library).
3. **Experience level is the strongest numeric correlate of salary** among
   the fields tested - the clearest single feature for the Phase 6 salary
   predictor. `work_year` shows a small *negative* correlation with salary
   (-0.125) - almost certainly a composition effect (a growing share of
   lower-USD India rows in later years pulling the global average down),
   not real market decline. This needs to be controlled for (e.g. region
   as a covariate) before any "salaries are falling" claim is made in the
   BI layer.
4. **Role family, experience level, and remote status all show
   statistically significant relationships with each other**
   (ANOVA p<0.001, Chi-square p<0.001 for both contingency tests) - none of
   this is assumed, all of it is tested here.
5. **Remote vs. on-site pay does NOT differ significantly market-wide**
   (Welch's t-test, p=0.146) - this is a real, sometimes counterintuitive
   finding worth stating plainly rather than forcing a "remote pays more"
   narrative. The effect exists but flips sign by role family (Phase 3,
   Q32/Q62), so the BI layer should let users slice by role rather than
   show one blanket remote-premium KPI.

**Next**: Phase 5 turns these validated relationships into engineered
features (seniority bands, skill-proxy scores, competitiveness indices)
for the ML models in Phase 6.""")

# ------------------------------------------------------------
notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

NB_PATH.write_text(json.dumps(notebook, indent=1))
print(f"Wrote notebook: {NB_PATH} ({len(cells)} cells)")
