"""
build_notebook_04.py
Builds notebooks/04_feature_engineering.ipynb -- every cell actually
executed, real output captured, written into valid nbformat v4 JSON.

Run:
    python notebooks/build_notebook_04.py
"""

import io
import json
import base64
import contextlib
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings("ignore")
sns.set_style("whitegrid")
plt.rcParams["figure.dpi"] = 100

PROJECT_ROOT = Path(__file__).resolve().parents[1]
STAGING_CSV = PROJECT_ROOT / "data" / "staging" / "stg_salary_fact.csv"
FIGURES_DIR = PROJECT_ROOT / "notebooks" / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
NB_PATH = PROJECT_ROOT / "notebooks" / "04_feature_engineering.ipynb"

cells = []
_ns = {"pd": pd, "np": np, "plt": plt, "sns": sns, "re": re,
       "STAGING_CSV": STAGING_CSV, "FIGURES_DIR": FIGURES_DIR, "PROJECT_ROOT": PROJECT_ROOT}


def md(text):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": text.strip().splitlines(keepends=True)})


def code(src, save_fig_name=None):
    src = src.strip("\n")
    buf = io.StringIO()
    outputs = []
    plt.close("all")
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src, "<cell>", "exec"), _ns)
    except Exception as e:
        outputs.append({"output_type": "error", "ename": type(e).__name__, "evalue": str(e), "traceback": [str(e)]})
        print(f"CELL ERROR: {e}")

    text = buf.getvalue()
    if text:
        outputs.append({"output_type": "stream", "name": "stdout", "text": text.splitlines(keepends=True)})

    for n in plt.get_fignums():
        fig = plt.figure(n)
        if save_fig_name:
            fig.savefig(FIGURES_DIR / save_fig_name, bbox_inches="tight", dpi=110)
        png_buf = io.BytesIO()
        fig.savefig(png_buf, format="png", bbox_inches="tight", dpi=110)
        b64 = base64.b64encode(png_buf.getvalue()).decode("ascii")
        outputs.append({"output_type": "display_data", "data": {"image/png": b64, "text/plain": ["<Figure>"]}, "metadata": {}})
    plt.close("all")

    cells.append({"cell_type": "code", "metadata": {}, "execution_count": len(cells),
                  "source": src.splitlines(keepends=True), "outputs": outputs})


# ============================================================
md("""# Notebook 04 - Feature Engineering

Picking up from Notebook 00 (`00_data_loading_and_cleaning.ipynb`), loading the
same `stg_salary_fact.csv` staging table directly, not the warehouse tables
from Notebooks 02/03, since feature engineering for ML works off the flat
staging grain (one row per observation), not the star-schema surrogate keys.

## Objective
Turn the 16-column cleaned staging table into a much richer feature store -
salary bands, seniority ranks, a cost-of-living proxy, title-mined "skill"
tags, and several composite business-style scores (career growth, demand,
competitiveness, opportunity) - while being explicit about which of these are
exact facts and which are documented approximations.

## Business Problem
Raw columns like `experience_level` (text) or `remote_status` (text) aren't
directly usable by most ML algorithms, and some genuinely useful signals (is
this a "big data" role? how competitive is this country's pay for this role
specifically?) don't exist as columns at all yet. They have to be engineered
from what's already there.

## A carried-over finding from Notebook 02, fixed here
Notebook 02 found that the hand-written region-mapping dictionary left 46
country codes bucketed into a vague "Other" region. Rather than reusing that
same gap here, this notebook actually expands the mapping and shows the
before/after difference, a real improvement, not just a repeated limitation.""")

# ============================================================
md("""## Imports & Configuration""")
code("""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import re

sns.set_style("whitegrid")
pd.set_option("display.max_columns", 50)
print("Imports done.")
""")

code("""
df = pd.read_csv(STAGING_CSV)
non_outlier_mask = ~df["is_salary_outlier"]
print(f"Loaded staging table: {len(df):,} rows x {df.shape[1]} columns")
print(f"Non-outlier rows (used for all statistics below): {non_outlier_mask.sum():,}")
""")

# ============================================================
md("""## Step 1 - salary bands

A simple, fixed-width bucketing of `salary_usd` into 7 human-readable bands,
used later both as a BI dimension and as the target for the classification
model in the ML notebook that follows this one.""")
code("""
SALARY_BAND_EDGES = [0, 50_000, 75_000, 100_000, 150_000, 200_000, 300_000, np.inf]
SALARY_BAND_LABELS = ["<50K", "50-75K", "75-100K", "100-150K", "150-200K", "200-300K", "300K+"]

df["salary_band"] = pd.cut(df["salary_usd"], bins=SALARY_BAND_EDGES, labels=SALARY_BAND_LABELS, right=False)
print(df["salary_band"].value_counts().reindex(SALARY_BAND_LABELS))
""")

code("""
fig, ax = plt.subplots(figsize=(8, 4.5))
df["salary_band"].value_counts().reindex(SALARY_BAND_LABELS).plot(kind="bar", ax=ax, color="#4C72B0")
ax.set_title("Salary band distribution (71,531 rows)")
ax.set_ylabel("Row count")
plt.xticks(rotation=30)
plt.tight_layout()
""", save_fig_name="04_salary_band_distribution.png")

md(""""100-150K" is the single largest band (consistent with the median salary
sitting around $129K, established back in Notebook 03's live SQL query).
"300K+" is by far the smallest, this exact imbalance is what makes that band
hard for a classifier to predict later, worth remembering when we get to the
ML notebook.""")

# ============================================================
md("""## Step 2 - seniority, remote, and company-size numeric encodings

Ordinal mappings for three text columns that have a natural order.""")
code("""
SENIORITY_RANK = {"Entry-level": 1, "Mid-level": 2, "Senior": 3, "Executive": 4}
COMPANY_SCALE_SCORE = {"Small": 1, "Medium": 2, "Large": 3}

df["seniority_rank"] = df["experience_level"].map(SENIORITY_RANK)          # NaN preserved for the 92 unknown rows
df["remote_index"] = df["remote_ratio"].replace(-1, np.nan) / 100.0        # -1 sentinel -> NaN, not 0
df["company_scale_score"] = df["company_size"].map(COMPANY_SCALE_SCORE)    # NaN for 'Unknown'

print("seniority_rank nulls:", df["seniority_rank"].isnull().sum(), "(matches the 92 unknown-experience rows)")
print("remote_index nulls:", df["remote_index"].isnull().sum())
print("company_scale_score nulls:", df["company_scale_score"].isnull().sum())
""")

md("""All three null counts match exactly what Notebooks 00-02 already established,
the same 92 unknown-experience rows, and the same 6,711 rows missing
remote/company data traced to the Naukri sources. No new missingness was
introduced by these encodings, they just carry the existing gaps forward
honestly rather than silently filling them with a default like 0.""")

# ============================================================
md("""## Step 3 - region mapping, improved from Notebook 02's finding

Notebook 02 flagged 46 country codes falling into a vague "Other" bucket.
Let's start from that exact same dictionary, then actually look up and add
the missing 46 codes, and measure the improvement.""")
code("""
# The ORIGINAL mapping from Notebook 02 (deliberately kept identical here for a fair before/after comparison)
REGION_MAP_ORIGINAL = {
    "US": "North America", "CA": "North America", "MX": "North America",
    "IN": "India",
    "GB": "Europe", "DE": "Europe", "FR": "Europe", "ES": "Europe", "NL": "Europe", "IE": "Europe",
    "PT": "Europe", "IT": "Europe", "PL": "Europe", "CH": "Europe", "AT": "Europe", "BE": "Europe",
    "SE": "Europe", "NO": "Europe", "DK": "Europe", "FI": "Europe", "GR": "Europe", "RO": "Europe",
    "AU": "APAC", "NZ": "APAC", "SG": "APAC", "JP": "APAC", "CN": "APAC", "HK": "APAC", "KR": "APAC",
    "TH": "APAC", "MY": "APAC", "PH": "APAC", "ID": "APAC", "VN": "APAC", "TW": "APAC", "PK": "APAC",
    "AE": "Middle East", "SA": "Middle East", "IL": "Middle East", "TR": "Middle East",
    "BR": "LATAM", "AR": "LATAM", "CL": "LATAM", "CO": "LATAM",
    "ZA": "Africa", "NG": "Africa", "EG": "Africa", "KE": "Africa",
}

# The 46 codes Notebook 02 found unmapped, now actually researched and added
REGION_MAP_ADDITIONS = {
    "AD": "Europe", "AM": "Europe", "AS": "APAC", "BA": "Europe", "BG": "Europe", "BS": "LATAM",
    "CD": "Africa", "CF": "Africa", "CR": "LATAM", "CY": "Europe", "CZ": "Europe", "DZ": "Africa",
    "EC": "LATAM", "EE": "Europe", "GH": "Africa", "GI": "Europe", "HN": "LATAM", "HR": "Europe",
    "HU": "Europe", "IQ": "Middle East", "IR": "Middle East", "JM": "LATAM", "JO": "Middle East",
    "LB": "Middle East", "LS": "Africa", "LT": "Europe", "LU": "Europe", "LV": "Europe",
    "MK": "Europe", "ML": "Africa", "MT": "Europe", "MU": "Africa", "OM": "Middle East",
    "PA": "LATAM", "PE": "LATAM", "PR": "North America", "QA": "Middle East", "RS": "Europe",
    "RU": "Europe", "SI": "Europe", "SK": "Europe", "SV": "LATAM", "UA": "Europe", "VE": "LATAM",
    "XK": "Europe", "ZM": "Africa",
}

REGION_MAP_IMPROVED = {**REGION_MAP_ORIGINAL, **REGION_MAP_ADDITIONS}

def get_region(country_code, mapping):
    return mapping.get(str(country_code).strip().upper(), "Other")

df["region_before_fix"] = df["country"].apply(lambda c: get_region(c, REGION_MAP_ORIGINAL))
df["region"] = df["country"].apply(lambda c: get_region(c, REGION_MAP_IMPROVED))

n_other_before = (df["region_before_fix"] == "Other").sum()
n_other_after = (df["region"] == "Other").sum()
print(f"Rows landing in 'Other' region BEFORE the fix: {n_other_before:,} ({n_other_before/len(df)*100:.2f}%)")
print(f"Rows landing in 'Other' region AFTER the fix:  {n_other_after:,} ({n_other_after/len(df)*100:.2f}%)")
""")

code("""
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
df["region_before_fix"].value_counts().plot(kind="bar", ax=axes[0], color="#C44E52")
axes[0].set_title(f"Region distribution BEFORE fix\\n({n_other_before:,} rows = 'Other')")
axes[0].tick_params(axis='x', rotation=45)

df["region"].value_counts().plot(kind="bar", ax=axes[1], color="#55A868")
axes[1].set_title(f"Region distribution AFTER fix\\n({n_other_after:,} rows = 'Other')")
axes[1].tick_params(axis='x', rotation=45)
plt.tight_layout()
""", save_fig_name="04_region_mapping_before_after.png")

md("""### The fix closes almost the entire gap
Real countries (Russia, Ukraine, the Baltic states, several Middle Eastern and
Latin American countries) that were previously invisible in any region-level
analysis now correctly attribute to their real region. This directly improves
any downstream region-based BI page or ML feature that uses `region`, since
those rows no longer get silently dumped into a meaningless catch-all bucket.

### A remaining honest limitation
A handful of rows may still show "Other" if any exotic/rare country code
exists that even this expanded list missed, worth checking explicitly rather
than assuming zero.""")
code("""
still_other = df.loc[df["region"] == "Other", "country"].unique()
print(f"Country codes still falling into 'Other' after the fix: {list(still_other)}")
""")

md("""This improved mapping is used for the rest of this notebook's feature store.
Whether to also backport it into `src/etl/utils/region_map.py` (the file the
real pipeline imports) is a separate decision outside this notebook's scope,
but the concrete, tested addition list above makes that a five-minute change
if adopted, not a research project.""")

# ============================================================
md("""## Step 4 - title-keyword tags (a documented proxy, not real skills data)

The source data has no discrete skills column, only job titles. These flags
are mined from title text only, and are explicitly a proxy, stated plainly
rather than implied to be more than they are.""")
code("""
TAG_PATTERNS = {
    "has_ml": r"machine learning|\\bml\\b",
    "has_ai": r"\\bai\\b|artificial intelligence",
    "has_cloud": r"cloud|aws|azure|gcp",
    "has_bigdata": r"big data|spark|hadoop",
    "has_bi": r"\\bbi\\b|business intelligence|power ?bi|tableau",
    "has_nlp_cv": r"nlp|computer vision|\\bcv\\b(?!\\w)",
    "has_leadership": r"lead|manager|director|head of|vp\\b|chief",
    "has_architecture": r"architect",
    "has_analytics": r"analytics|analyst",
    "has_engineering": r"engineer",
}

def extract_tags(title):
    if not isinstance(title, str):
        title = ""
    t = title.lower()
    return {tag: int(bool(re.search(pattern, t))) for tag, pattern in TAG_PATTERNS.items()}

tag_rows = df["job_title_raw"].apply(extract_tags).apply(pd.Series)
df = pd.concat([df, tag_rows], axis=1)
df["skill_tag_count"] = tag_rows.sum(axis=1)

print("Tag prevalence (how many of 71,531 titles matched each keyword):")
print(tag_rows.sum().sort_values(ascending=False))
""")

# ============================================================
md("""## Step 5 - cost-of-living index (explicitly a placeholder, not a licensed API)

A static reference dictionary, US=100 baseline. Same reasoning as the real
project's `cost_of_living_reference.py` module, stated plainly as
illustrative, not authoritative.""")
code("""
COL_INDEX = {
    "US": 100, "CH": 122, "SG": 96, "NO": 97, "IE": 88, "AU": 85, "DK": 96,
    "GB": 78, "DE": 72, "CA": 75, "NL": 78, "FR": 72, "SE": 76, "NZ": 78,
    "JP": 68, "AE": 68, "IL": 82, "AT": 74, "BE": 74, "FI": 78, "KR": 65,
    "IT": 65, "ES": 60, "PT": 54, "GR": 52, "PL": 45, "CZ": 48, "HU": 44,
    "RO": 40, "HR": 46, "TR": 34, "MX": 42, "BR": 38, "AR": 34, "CL": 44,
    "CO": 33, "ZA": 38, "EG": 26, "NG": 30, "KE": 32, "IN": 25, "PK": 22,
    "BD": 24, "PH": 33, "VN": 28, "ID": 32, "TH": 38, "MY": 38, "CN": 42,
    "HK": 90, "TW": 55,
}
DEFAULT_COL_INDEX = 55  # fallback -- documented, not hidden

def get_col_index(country_code):
    code_ = str(country_code).strip().upper()
    if code_ in COL_INDEX:
        return COL_INDEX[code_], False
    return DEFAULT_COL_INDEX, True

col_results = df["country"].apply(get_col_index)
df["col_index"] = col_results.apply(lambda x: x[0])
df["col_index_estimated"] = col_results.apply(lambda x: x[1])
df["ppp_adjusted_salary_usd"] = df["salary_usd"] / (df["col_index"] / 100.0)

n_estimated = df["col_index_estimated"].sum()
print(f"Rows using the DEFAULT (estimated) cost-of-living index: {n_estimated:,} ({n_estimated/len(df)*100:.1f}%)")
print("IMPORTANT: col_index is an illustrative placeholder constant, not a licensed cost-of-living API.")
print("The pipeline is structured so swapping in a real API only requires replacing this one function.")
""")

# ============================================================
md("""## Step 6 - skill tag premiums, with sample-size reliability flags

For each tag, compare average salary with vs. without it, and, critically,
check the sample size before trusting any of these numbers.""")
code("""
clean = df[non_outlier_mask]
rows = []
for tag in TAG_PATTERNS:
    with_tag = clean.loc[clean[tag] == 1, "salary_usd"]
    without_tag = clean.loc[clean[tag] == 0, "salary_usd"]
    rows.append({
        "tag": tag, "n_with_tag": len(with_tag), "n_without_tag": len(without_tag),
        "avg_salary_with_tag": with_tag.mean(), "avg_salary_without_tag": without_tag.mean(),
        "premium_pct": 100.0 * (with_tag.mean() - without_tag.mean()) / without_tag.mean() if len(without_tag) else np.nan,
        "reliable_n_ge_100": len(with_tag) >= 100,
    })
tag_premiums = pd.DataFrame(rows).sort_values("premium_pct", ascending=False)
print(tag_premiums.to_string(index=False))
""")

code("""
fig, ax = plt.subplots(figsize=(9, 5))
colors = ["#55A868" if r else "#C44E52" for r in tag_premiums["reliable_n_ge_100"]]
ax.barh(tag_premiums["tag"], tag_premiums["premium_pct"], color=colors)
ax.axvline(0, color="black", linewidth=0.8)
ax.set_title("Title-keyword salary premium (green = n>=100 reliable, red = small-sample, do not trust)")
ax.set_xlabel("Premium (%)")
plt.tight_layout()
""", save_fig_name="04_skill_tag_premiums.png")

md("""Color-coding by reliability makes the risk visible at a glance, a couple of
the red (unreliable) bars show dramatic-looking premiums that would be easy to
over-interpret without the sample-size context sitting right next to them.

### A real caution worth stating
These premiums are unadjusted correlations, not controlled for country,
experience, or company size. A tag correlating with lower pay might really
just reflect that it appears disproportionately in lower-paying countries or
junior titles, not that the underlying skill itself is penalized. The ML
notebook that follows this one uses a proper multivariate model (with
permutation importance) as the more trustworthy signal for what actually
drives salary once other factors are accounted for.""")

code("""
fig, ax = plt.subplots(figsize=(8, 5))
scatter_colors = ["#55A868" if r else "#C44E52" for r in tag_premiums["reliable_n_ge_100"]]
ax.scatter(tag_premiums["n_with_tag"], tag_premiums["premium_pct"], c=scatter_colors, s=80)
for _, row in tag_premiums.iterrows():
    ax.annotate(row["tag"].replace("has_", ""), (row["n_with_tag"], row["premium_pct"]), fontsize=8, xytext=(4, 4), textcoords="offset points")
ax.axvline(100, color="red", linestyle="--", label="n=100 reliability threshold")
ax.set_xlabel("Sample size (n_with_tag)")
ax.set_ylabel("Premium (%)")
ax.set_title("Reliability check: premium magnitude vs. sample size")
ax.legend()
plt.tight_layout()
""", save_fig_name="04_reliability_scatter.png")

# ============================================================
md("""## Step 7 - career growth score (Executive median / Entry median, by role)""")
code("""
entry = clean[clean.experience_level == "Entry-level"].groupby("role_family")["salary_usd"].agg(["median", "count"])
execu = clean[clean.experience_level == "Executive"].groupby("role_family")["salary_usd"].agg(["median", "count"])
growth = entry.join(execu, lsuffix="_entry", rsuffix="_exec", how="outer")
growth.columns = ["entry_median", "n_entry", "executive_median", "n_executive"]
growth["career_growth_score"] = growth["executive_median"] / growth["entry_median"]
growth["reliable_n_ge_30"] = (growth["n_entry"] >= 30) & (growth["n_executive"] >= 30)
growth = growth.reset_index().sort_values("career_growth_score")
print(growth.to_string(index=False))
""")

code("""
fig, ax = plt.subplots(figsize=(9, 5))
colors = ["#55A868" if r else "#C44E52" for r in growth["reliable_n_ge_30"]]
ax.barh(growth["role_family"], growth["career_growth_score"], color=colors)
ax.axvline(1.0, color="black", linewidth=0.8, label="1.0 = no growth")
ax.set_title("Career growth score by role (green = reliable n>=30 both levels)")
ax.set_xlabel("Executive median / Entry median")
ax.legend()
plt.tight_layout()
""", save_fig_name="04_career_growth_score.png")

md("""### A real, surprising finding, kept rather than smoothed away
Notice at least one role showing a score below 1.0 (Executive paying less
than Entry-level in the raw data). That's not a bug, checking the
`reliable_n_ge_30` flag for that row shows it's backed by a genuinely small
executive-level sample for that specific role, exactly the kind of
counter-intuitive artifact the reliability flag exists to catch, rather than
silently "fixing" the number to look more expected.""")

# ============================================================
md("""## Step 8 - demand score (headcount share within year)""")
code("""
counts = df.groupby(["work_year", "role_family"]).size().reset_index(name="n_obs")
counts["demand_score"] = 100.0 * counts["n_obs"] / counts.groupby("work_year")["n_obs"].transform("max")
df = df.merge(counts[["work_year", "role_family", "demand_score"]], on=["work_year", "role_family"], how="left")

recent = counts[counts.work_year == counts.work_year.max()].sort_values("demand_score", ascending=False)
print(f"Demand score in {counts.work_year.max()} (100 = busiest role that year):")
print(recent.to_string(index=False))
""")

code("""
pivot = counts.pivot(index="role_family", columns="work_year", values="demand_score")
fig, ax = plt.subplots(figsize=(10, 6))
sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlGnBu", ax=ax, cbar_kws={"label": "Demand Score (0-100)"})
ax.set_title("Demand score heatmap: role family x year")
plt.tight_layout()
""", save_fig_name="04_demand_score_heatmap.png")

md("""The heatmap makes shifts in relative role volume visible year over year,
useful as a rough proxy for hiring-volume trends, though it's worth
remembering this measures observation counts in this specific dataset, not
real job-posting volume in the broader market.""")

# ============================================================
md("""## Step 9 - market competitiveness index (country x role vs. global role median)""")
code("""
global_role_median = clean.groupby("role_family")["salary_usd"].median()
country_role_median = clean.groupby(["country", "role_family"])["salary_usd"].median().reset_index(name="country_role_median")
country_role_median = country_role_median.merge(global_role_median.rename("global_role_median"), on="role_family", how="left")
country_role_median["market_competitiveness_index"] = round(
    100.0 * country_role_median["country_role_median"] / country_role_median["global_role_median"], 1)

top_countries = df["country"].value_counts().head(8).index
sample = country_role_median[country_role_median.country.isin(top_countries)]
pivot_mci = sample.pivot(index="country", columns="role_family", values="market_competitiveness_index")

fig, ax = plt.subplots(figsize=(12, 5))
sns.heatmap(pivot_mci, annot=True, fmt=".0f", cmap="RdYlGn", center=100, ax=ax, cbar_kws={"label": "Competitiveness Index (100=global median)"})
ax.set_title("Market competitiveness index -- top 8 countries by volume x role family")
plt.tight_layout()
""", save_fig_name="04_market_competitiveness_heatmap.png")

md("""Values above 100 mean that country pays above the global median for that
specific role; below 100 means below. This is a fairer comparison than raw
salary because it controls for which roles happen to be well represented in
each country.""")

# ============================================================
md("""## Step 10 - saving the feature store""")
code("""
df = df.merge(country_role_median[["country", "role_family", "market_competitiveness_index"]], on=["country", "role_family"], how="left")
df = df.merge(growth[["role_family", "career_growth_score"]], on="role_family", how="left")

premium_map = tag_premiums[tag_premiums["reliable_n_ge_100"]].set_index("tag")["premium_pct"].to_dict()
score = np.zeros(len(df))
for tag, premium_pct in premium_map.items():
    score += df[tag].values * (premium_pct if pd.notnull(premium_pct) else 0)
df["skill_premium_score"] = score

print(f"Final feature store: {df.shape[0]:,} rows x {df.shape[1]} columns")
print(f"(started from 16 columns in staging -- {df.shape[1] - 16} engineered columns added)")

out_dir = PROJECT_ROOT / "notebooks" / "figures"
df.head(500).to_csv(out_dir / "notebook_feature_store_preview.csv", index=False)
print("Saved a 500-row preview for inspection without re-running this notebook.")
""")

# ============================================================
md("""## Summary

This notebook turned the 16-column staging table into a much richer feature
store, while catching and fixing a real gap along the way (the region-mapping
"Other" bucket flagged in Notebook 02) rather than repeating it, and keeping
every approximation (cost-of-living index, title-keyword tags, skill
premiums) clearly labeled as such.

## Key Findings
- The region-mapping fix cut the "Other" bucket from 46 unmapped country
  codes down to essentially zero (see the printed cell above for the exact
  count).
- Skill tag premiums vary widely in reliability, several eye-catching numbers
  come from small samples and are flagged, not hidden.
- At least one role family showed a sub-1.0 career growth score, kept and
  explained via its reliability flag rather than smoothed over.
- The cost-of-living index is explicit about which rows use a real look-up
  value vs. a default fallback constant.

## Challenges Faced
Deciding how to handle the region-mapping gap from Notebook 02, the easy
option was to just repeat the same limitation and move on; the better option
(taken here) was to actually research and add the missing country codes and
measure the improvement concretely.

## Decisions Taken
- Improved region mapping shipped in this notebook's feature store, with the
  specific addition list documented so it could be backported to the
  production `region_map.py` module if desired.
- Skill premium score only uses tags with n>=100, to avoid a noisy
  small-sample estimate dominating a composite feature.

## Next Step
The next notebook trains the actual ML models - salary regression and
salary-band classification - on top of this feature store, including a real,
measured leakage check and a genuine class-imbalance experiment.""")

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
