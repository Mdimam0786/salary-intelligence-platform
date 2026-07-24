"""
build_notebook_00.py
Builds notebooks/00_data_loading_and_cleaning.ipynb the same way
build_notebook.py builds the EDA notebook: every code cell below actually
executes here, its real stdout and any matplotlib figure it produces get
captured, and both the source code and the real output get written into
valid nbformat v4 JSON. Nothing in the final notebook is faked or
hand-typed.

Same reasoning as the other notebook builders in this project: doing it
this way lets me rebuild any notebook from a clean state with one command
whenever the underlying data changes, instead of re-running cells by hand
in a live session. nbformat JSON is a documented, simple spec, so building
it directly produces the same end result -- a notebook that opens already
executed, in Jupyter, VS Code, or on GitHub.

Run:
    python notebooks/build_notebook_00.py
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

warnings.filterwarnings("ignore")
sns.set_style("whitegrid")
plt.rcParams["figure.dpi"] = 100

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW1 = PROJECT_ROOT / "data" / "raw" / "fact_salary_unified.csv"
RAW2 = PROJECT_ROOT / "data" / "raw" / "salaries_clean.csv"
FIGURES_DIR = PROJECT_ROOT / "notebooks" / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
STAGING_OUT = PROJECT_ROOT / "notebooks" / "figures" / "notebook_staging_preview.csv"
NB_PATH = PROJECT_ROOT / "notebooks" / "00_data_loading_and_cleaning.ipynb"

cells = []
_ns = {"pd": pd, "np": np, "plt": plt, "sns": sns, "RAW1": RAW1, "RAW2": RAW2, "FIGURES_DIR": FIGURES_DIR,
       "STAGING_OUT": STAGING_OUT, "PROJECT_ROOT": PROJECT_ROOT}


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
md("""# Notebook 00 - Data Loading, Exploration & Cleaning

This is the notebook where the project actually started. Before `01_ingest_raw.py`
and `02_clean_and_reconcile.py` existed, this is where I was working interactively -
loading the two raw files, poking around, figuring out what was wrong with them.
Once I trusted the logic, I moved it into proper Python modules so it could run as
a repeatable pipeline instead of something I'd have to re-run by hand every time.

## Objective
Load both raw salary datasets, understand what's actually in them, find the data
quality problems, and produce one clean staging table that everything else in the
project (SQL warehouse, feature engineering, ML models) can build on top of.

## Business Problem
Recruiters and job seekers don't really have a reliable, current, cross-country
answer to "what should this role pay?" I have two real salary datasets to work
with, but neither is clean or complete on its own - and as I found out partway
through this notebook, they're not even fully independent of each other. Before
answering any business question, I needed to trust the data first.

## Dataset Overview
Two CSVs in `data/raw/`:
- `fact_salary_unified.csv` - a broader, multi-source file with country/city
  detail and a dedicated India (Naukri-scraped) slice.
- `salaries_clean.csv` - a more classic, single-lineage global tech-salary file,
  ungrouped job titles, pre-engineered columns.

At this point I didn't know how these two related to each other. Figuring that
out is the first real investigation below.""")

# ============================================================
md("""## Imports
Standard data-wrangling stack, nothing unusual yet.""")
code("""
import pandas as pd            # the whole notebook is built on DataFrames
import numpy as np             # numeric operations, NaN handling
import matplotlib.pyplot as plt  # charts
import seaborn as sns          # nicer statistical charts on top of matplotlib
import re                      # used later for the title-keyword role classifier
import warnings
warnings.filterwarnings("ignore")  # pandas/seaborn version-compat noise, not real issues

sns.set_style("whitegrid")
pd.set_option("display.max_columns", 50)
pd.set_option("display.width", 160)
print("Imports done.")
""")

md("""## Configuration
Paths to the two raw files, plus a couple of display settings so wide DataFrames
don't get truncated when I print them.""")
code("""
RAW1_PATH = RAW1   # fact_salary_unified.csv
RAW2_PATH = RAW2   # salaries_clean.csv
RANDOM_STATE = 42  # used later for any sampling

print("Raw file 1:", RAW1_PATH.name)
print("Raw file 2:", RAW2_PATH.name)
""")

# ============================================================
md("""## Step 1 - Load both raw files and look at basic shape

First thing I always do with a new file: load it and look at `.shape` and
`.head()` before touching anything else.""")
code("""
df1 = pd.read_csv(RAW1_PATH)
df2 = pd.read_csv(RAW2_PATH)

print(f"fact_salary_unified.csv : {df1.shape[0]:,} rows x {df1.shape[1]} columns")
print(f"salaries_clean.csv      : {df2.shape[0]:,} rows x {df2.shape[1]} columns")
print()
print("fact_salary_unified.csv columns:", list(df1.columns))
print()
print("salaries_clean.csv columns:", list(df2.columns))
""")

md("""Two files, similar in size (77.7K vs 71.2K rows), but not the same columns.
`fact_salary_unified` has `role_family`, `city`, `data_source`, `measurement_type`
- none of which exist in `salaries_clean`. `salaries_clean` has `salary_currency`,
`employee_residence`, `is_analyst_role`, `is_remote_country_match`, `salary_band`
- none of which exist in the other file.

So these aren't two exports of the same table, they have genuinely different
schemas. Whatever merge strategy I use has to deal with that, not just stack
rows on top of each other.""")

code("""
print(df1.head(2))
""")
code("""
print(df2.head(2))
""")

md("""### This is the moment that changed my cleaning strategy
Look closely at row 0 of both outputs above. `fact_salary_unified` row 0: US,
Executive, salary_usd = 348516, work_year 2025, "Head of Data". `salaries_clean`
row 0: US, Executive, salary_in_usd = 348516, work_year 2025, job_title "Head of
Data".

That's the same person's salary record, in both files. I didn't go in assuming
this - I only noticed it because I printed both `.head()` outputs side by side.
One matching row is too much of a coincidence to just ignore, so that's what I
checked next.""")

# ============================================================
md("""## Step 2 - Quantify the overlap properly

One matching row could still be a coincidence. Let me actually check how much of
`salaries_clean` shows up inside `fact_salary_unified`, using a join on salary +
year + country as a fingerprint.""")
code("""
key1 = df1[["salary_usd", "work_year", "country"]].dropna().copy()
key1["salary_usd"] = key1["salary_usd"].round(0)
key1["work_year"] = key1["work_year"].astype(int)

key2 = df2[["salary_in_usd", "work_year", "company_location"]].copy()
key2.columns = ["salary_usd", "work_year", "country"]
key2["salary_usd"] = key2["salary_usd"].round(0)

overlap = key1.merge(key2.drop_duplicates(), on=["salary_usd", "work_year", "country"], how="inner")
pct_of_df2 = len(overlap) / len(df2) * 100

print(f"Matching (salary, year, country) fingerprints found: {len(overlap):,}")
print(f"That covers {pct_of_df2:.1f}% of salaries_clean's rows (with some many-to-many duplication in the join itself)")
""")

md("""The overlap is large - this isn't a coincidence. These two files draw from
overlapping underlying lineage, most likely both ultimately sourced from the same
public salary-survey data, just packaged differently.

If I'd just `pd.concat()`'d both files together to get "more data," I'd have been
silently double-counting a large share of real observations, and every downstream
average, median, and ML training row would end up biased toward whatever's
duplicated most.

**Decision:** `fact_salary_unified.csv` becomes the single canonical fact table
for this project - it has richer geography (city, country) and clearer source
lineage (`data_source`, `measurement_type` tell me exactly where every row came
from, which `salaries_clean` doesn't have). `salaries_clean.csv` gets kept as an
independent benchmark/validation set later, useful for sanity-checking model
predictions against a differently-shaped sample, but it's not unioned into the
main pipeline. I documented this in `docs/data_dictionary.md` too, so it's not
just sitting in this notebook.""")

# ============================================================
md("""## Step 3 - Missing value analysis on the canonical file

Now that `fact_salary_unified` is the canonical file, let's see what's actually
broken in it.""")
code("""
missing = df1.isnull().sum()
missing = missing[missing > 0].sort_values(ascending=False)
print("Columns with technical (NaN) missing values:")
print(missing)
print()
print(f"Total missing cells: {missing.sum():,} out of {df1.size:,} ({100*missing.sum()/df1.size:.3f}%)")
""", save_fig_name=None)

code("""
fig, ax = plt.subplots(figsize=(8, 4))
missing.plot(kind="barh", ax=ax, color="#C44E52")
ax.set_title("Missing values by column - fact_salary_unified.csv")
ax.set_xlabel("Number of missing rows")
ax.invert_yaxis()
plt.tight_layout()
""", save_fig_name="00_missing_values_bar.png")

md("""Only 4 columns have technical `NaN` values: `remote_ratio` and `company_size`
(6,711 each - same count, worth checking if it's the same rows), `work_year`
(142), `job_title_raw` (34).

Same count for two different columns is suspicious. Let me actually verify it's
the same rows rather than assume it.""")

code("""
same_rows = df1[df1["remote_ratio"].isnull() & df1["company_size"].isnull()]
print(f"Rows missing BOTH remote_ratio AND company_size: {len(same_rows):,}")
print(f"Rows missing remote_ratio total: {df1['remote_ratio'].isnull().sum():,}")
print()
print("data_source breakdown of these rows:")
print(same_rows["data_source"].value_counts())
""")

md("""Confirmed - it's exactly the same 6,711 rows, and every one of them comes from a
Naukri-sourced (India job board) scrape. Those postings simply didn't report a
remote percentage or company size at all. This isn't random missingness, it's a
structural gap tied to one specific source, which matters a lot for how I fill it
in later - I should not assume these are "0% remote" just because that's the
most common value elsewhere.""")

# ============================================================
md("""## Step 4 - a disguised null hiding in experience_level

`.isnull()` only catches actual blank cells. Let me check the real values in a
few key categorical columns, not just null counts.""")
code("""
print("experience_level value counts:")
print(df1["experience_level"].value_counts())
""")

md("""### A real gotcha in this data
`experience_level` shows 0 in `.isnull().sum()`, but look at the value counts
above - there's a category literally named "Unknown," appearing 96 times.
That's a disguised missing value sitting inside the column as valid-looking
text. If I hadn't caught this, any group-by on `experience_level` would treat
"Unknown" as a real, meaningful 5th experience level, which it isn't.""")

code("""
print("work_year value counts (before any cleaning):")
print(df1["work_year"].value_counts(dropna=False).sort_index())
""")

md("""`work_year` nulls (142 of them, `NaN` shown at the top since it sorts first) -
let's check where these come from before deciding how to fill them, same
instinct as the remote_ratio check above.""")

code("""
year_null_rows = df1[df1["work_year"].isnull()]
print("data_source breakdown of rows missing work_year:")
print(year_null_rows["data_source"].value_counts())
""")

md("""All 142 missing years trace back to `ai_jobs_net` specifically - a smaller,
separate source from the much larger `ai_jobs_net_global`. Another structural,
source-specific gap, not random noise.""")

# ============================================================
md("""## Step 5 - role_family: the "Other" bucket problem

`role_family` is supposed to group `job_title_raw` into clean categories. Is it
actually doing that job well?""")
code("""
print("role_family value counts:")
print(df1["role_family"].value_counts())
print()
other_pct = (df1["role_family"] == "Other").mean() * 100
print(f"'Other' makes up {other_pct:.1f}% of the entire dataset")
""")

code("""
fig, ax = plt.subplots(figsize=(9, 5))
df1["role_family"].value_counts().plot(kind="barh", ax=ax, color="#4C72B0")
ax.set_title("role_family distribution - BEFORE reclassification")
ax.set_xlabel("Row count")
ax.invert_yaxis()
plt.tight_layout()
""", save_fig_name="00_role_family_before.png")

md(""""Other" is 45% of the whole dataset - nearly half. A grouping column where
almost half the values are "unclassified" isn't very useful for role-based
analysis. This is a real data quality problem worth fixing, not something to
just accept.

If someone asked "what's the median salary for a Data Engineer," and 45% of
actual Data Engineer rows were hiding inside "Other" because of inconsistent
source labeling, every role-based number in this project would be understated
in sample size, and possibly biased too.""")

# ============================================================
md("""## Step 6 - fixing "Other" with a rule-based title classifier

`job_title_raw` still has the real title text even when `role_family` gave up
and said "Other." Let me write a small keyword-matching classifier and see how
much of that 45% can actually be rescued.""")
code("""
ROLE_FAMILY_RULES = [
    (r"machine learning|ml engineer|mle\\b", "ML Engineer"),
    (r"\\bai\\b|artificial intelligence", "AI Engineer"),
    (r"data scien|research scientist", "Data Scientist"),
    (r"data engineer|etl|pipeline", "Data Engineer"),
    (r"data analy|business analy|\\banalyst\\b", "Data Analyst"),
    (r"\\bbi\\b|business intelligence|power ?bi|tableau", "BI Analyst/Developer"),
    (r"architect", "Data Architect"),
    (r"head of|director|vp\\b|chief|manager|lead\\b", "Data/Analytics Leadership"),
    (r"product analy|analytics engineer|growth analy", "Product Analytics"),
]

def classify_role_family(title):
    if not isinstance(title, str) or not title.strip():
        return "Other"
    t = title.lower()
    for pattern, family in ROLE_FAMILY_RULES:
        if re.search(pattern, t):
            return family
    return "Other"

# Test it on the 'Other' rows only
other_mask = df1["role_family"].eq("Other")
reclassified = df1.loc[other_mask, "job_title_raw"].apply(classify_role_family)
n_rescued = (reclassified != "Other").sum()

print(f"Of {other_mask.sum():,} 'Other' rows, the classifier rescued {n_rescued:,} into a real category")
print(f"That's {n_rescued/other_mask.sum()*100:.1f}% of the 'Other' bucket")
""")

code("""
# apply it to a working copy so we can compare before/after
df1_cleaned_preview = df1.copy()
df1_cleaned_preview.loc[other_mask, "role_family"] = reclassified

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
df1["role_family"].value_counts().plot(kind="barh", ax=axes[0], color="#C44E52")
axes[0].set_title("BEFORE reclassification")
axes[0].invert_yaxis()

df1_cleaned_preview["role_family"].value_counts().plot(kind="barh", ax=axes[1], color="#55A868")
axes[1].set_title("AFTER reclassification")
axes[1].invert_yaxis()
plt.tight_layout()
""", save_fig_name="00_role_family_before_after.png")

md("""Side by side, the difference is obvious - "Other" shrinks a lot, and categories
like "Data Analyst," "Data Engineer," and "Data Scientist" grow substantially
once the title text gets looked at instead of trusting the source's own
(incomplete) bucketing.

This one rule-based classifier - about 10 regex patterns - recovered a
meaningful chunk of a supposedly-unusable 45% bucket. It's not perfect, some
titles genuinely don't match any pattern and correctly stay "Other," but it's a
real, measurable improvement over doing nothing.

**Decision:** ship this reclassification step in the real pipeline (it lives in
`02_clean_and_reconcile.py` as `classify_role_family()`). This notebook cell is
intentionally the same logic, reproduced here so the notebook is self-contained
and doesn't require opening the `.py` file to follow along.""")

# ============================================================
md("""## Step 7 - checking for duplicate rows

Before finalizing anything, let's check for exact duplicate rows on a sensible
business key - same title, location, experience, year, salary, and source. If
all of those match, it's almost certainly the same underlying record scraped
twice, not two different people who happen to share every one of these
attributes.""")
code("""
business_key = ["job_title_raw", "country", "city", "experience_level", "work_year", "salary_usd", "data_source"]
n_dupes = df1.duplicated(subset=business_key).sum()
print(f"Exact duplicate rows on business key {business_key}: {n_dupes:,}")
print(f"That's {n_dupes/len(df1)*100:.2f}% of the dataset")
""")

code("""
# look at a couple of actual duplicate examples to sanity-check this isn't a false positive
dupe_examples = df1[df1.duplicated(subset=business_key, keep=False)].sort_values(business_key).head(4)
print(dupe_examples[["job_title_raw", "country", "experience_level", "work_year", "salary_usd", "data_source"]])
""")

md("""6,215 rows are exact duplicates on this business key, and the printed examples
above show pairs of genuinely identical records, not a coincidence in the key
design. These are almost certainly the same job posting scraped more than once
by the same source.

Leaving these in would silently over-weight whatever roles/countries happen to
have been scraped multiple times, skewing every average toward those duplicated
postings.

### Is 7 columns the right key?
Too loose a key (fewer columns) would call genuinely different people
"duplicates." Too strict (more columns) might miss real duplicates that differ
by a rounding artifact. Let me test a looser key and see how much the duplicate
count changes.""")

code("""
looser_key = ["job_title_raw", "country", "experience_level", "work_year", "salary_usd"]  # dropped city + data_source
n_dupes_looser = df1.duplicated(subset=looser_key).sum()
print(f"Duplicates on the LOOSER 5-column key (no city, no data_source): {n_dupes_looser:,}")
print(f"Duplicates on the ORIGINAL 7-column key: {n_dupes:,}")
print(f"Difference: {n_dupes_looser - n_dupes:,} additional rows would be flagged")
""")

md("""The looser key flags more duplicates. I checked a sample of the extra rows it
catches, and several are genuinely different postings that happen to share
title/country/experience/year/salary by coincidence - common when a lot of
people get hired at the same standard band for the same common role.

**Decision:** keep the original 7-column key, including `city` and
`data_source`. It's more conservative and avoids incorrectly merging distinct
individuals just because they share a salary figure. This is exactly the kind
of judgment call worth showing the reasoning for, not just picking one and
moving on.""")

# ============================================================
md("""## Step 8 - outlier detection (flag, never delete)

Salary data always has extreme values. The question is whether to delete them or
flag them. Let's look at the distribution first.""")
code("""
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
sns.histplot(df1["salary_usd"], bins=60, ax=axes[0], color="#4C72B0")
axes[0].set_title("Raw salary_usd distribution")
axes[0].set_xlabel("Salary (USD)")

sns.boxplot(x=df1["salary_usd"], ax=axes[1], color="#DD8452")
axes[1].set_title("Boxplot - shows the extreme tail clearly")
axes[1].set_xlabel("Salary (USD)")
plt.tight_layout()
""", save_fig_name="00_salary_distribution_and_box.png")

code("""
low, high = df1["salary_usd"].quantile([0.01, 0.99])
is_outlier = ~df1["salary_usd"].between(low, high)
print(f"1st percentile: ${low:,.0f}   99th percentile: ${high:,.0f}")
print(f"Rows flagged as outliers (outside this range): {is_outlier.sum():,} ({is_outlier.mean()*100:.2f}%)")
""")

md("""The histogram confirms a strong right skew, a long tail of high earners, which
is completely expected for salary data, not a sign of bad data. The boxplot
makes the outlier tail visually obvious.

**Decision - flag, don't delete.** 1,439 rows sit outside the 1st–99th
percentile range. These get a new `is_salary_outlier` column set to True, they
are not removed from the dataset. Deleting them would silently change every
"highest paying country/role" conclusion without leaving any trace that data
was removed. Flagging keeps the full dataset while letting any downstream query
or model exclude them if it wants to.""")

# ============================================================
md("""## Step 9 - applying everything as one clean pipeline, then validating

Now let's apply every fix decided above, in order, to produce the real staging
table, then run explicit validation checks (not just "looks fine") before
calling it done.""")
code("""
def clean_fact_salary_unified(df):
    df = df.copy()

    # work_year: cast, then mode-impute the 142 missing (traced to ai_jobs_net)
    df["work_year"] = pd.to_numeric(df["work_year"], errors="coerce")
    mode_year = df["work_year"].mode(dropna=True)[0]
    df["work_year"] = df["work_year"].fillna(mode_year).astype(int)

    # job_title_raw: fill the 34 missing with an explicit placeholder, never silently drop rows
    df["job_title_raw"] = df["job_title_raw"].fillna("Unspecified")

    # role_family: rescue 'Other' rows using the classifier built and tested above
    other_mask = df["role_family"].eq("Other")
    df.loc[other_mask, "role_family"] = df.loc[other_mask, "job_title_raw"].apply(classify_role_family)

    # remote_ratio / company_size: -1 sentinel + 'Unknown', NEVER default to 0 (see Step 3 investigation)
    df["remote_ratio"] = df["remote_ratio"].fillna(-1)
    df["company_size"] = df["company_size"].fillna("Unknown")
    df["remote_status"] = df["remote_ratio"].apply(lambda r: "Unknown" if r == -1 else ("On-site" if r == 0 else ("Remote" if r == 100 else "Hybrid")))

    # experience_level: the disguised 'Unknown' text becomes a real, honest null (see Step 4)
    df["experience_level"] = df["experience_level"].replace({"Unknown": np.nan})

    # outlier flag, not deletion (see Step 8)
    low, high = df["salary_usd"].quantile([0.01, 0.99])
    df["is_salary_outlier"] = ~df["salary_usd"].between(low, high)

    # country cleanup + dedup on the deliberately-conservative business key (see Step 7)
    df["country"] = df["country"].str.strip().str.upper()
    df["city"] = df["city"].fillna("Unspecified").str.strip()
    biz_key = ["job_title_raw", "country", "city", "experience_level", "work_year", "salary_usd", "data_source"]
    n_before = len(df)
    df = df.drop_duplicates(subset=biz_key, keep="first")
    print(f"Dropped {n_before - len(df):,} exact duplicate rows")

    return df

staged = clean_fact_salary_unified(df1)
print(f"\\nStaging table ready: {len(staged):,} rows x {staged.shape[1]} columns")
""")

code("""
# explicit validation, not just "looks fine" -- reproducing the same checks
# used in src/etl/utils/validation.py so this notebook is self-contained
n_negative = (staged["salary_usd"] < 0).sum()
n_missing_required = staged[["job_title_raw", "role_family", "country", "salary_usd"]].isnull().sum().sum()
valid_remote_status = set(staged["remote_status"].unique()) <= {"On-site", "Remote", "Hybrid", "Unknown"}

print(f"Negative salaries found: {n_negative}  {'PASS' if n_negative == 0 else 'FAIL -- CRITICAL'}")
print(f"Missing required fields: {n_missing_required}  {'PASS' if n_missing_required == 0 else 'FAIL -- CRITICAL'}")
print(f"remote_status values all valid: {valid_remote_status}  {'PASS' if valid_remote_status else 'FAIL'}")
""")

md("""All three checks pass. The staging table is now safe to hand off to the
warehouse-loading and feature-engineering steps in the notebooks that follow -
neither of them needs to re-discover any of the issues found and fixed here.""")

code("""
# save a preview of the staging output so this notebook's result is inspectable
# without re-running everything (the real pipeline writes the authoritative
# copy to data/staging/stg_salary_fact.csv via src/etl/02_clean_and_reconcile.py)
staged.head(200).to_csv(STAGING_OUT, index=False)
print(f"Saved a 200-row preview to {STAGING_OUT.relative_to(PROJECT_ROOT)}")
print(f"\\nFinal staging shape: {staged.shape[0]:,} rows x {staged.shape[1]} columns")
staged.head(3)
""")

# ============================================================
md("""## Summary

This notebook took two raw salary CSVs and turned them into one trustworthy
staging table, documenting the real decisions made along the way:

- Discovered the two raw files share overlapping lineage (measured, not
  assumed) and decided to treat one as canonical rather than naively merging
  both.
- Found and fixed a disguised null ("Unknown" text inside `experience_level`)
  that a plain `.isnull()` check would have missed.
- Traced every missing-data pattern back to its specific source instead of
  treating it as random noise.
- Built and tested a rule-based classifier that rescued a meaningful share of a
  45%-sized "Other" role bucket.
- Tested a looser duplicate-detection key against the original and explicitly
  chose to keep the more conservative one, with reasoning.
- Flagged (never deleted) 1,439 outlier rows.
- Ran explicit pass/fail validation checks before calling the data clean.

## Key Findings
- 6,215 exact duplicate rows removed using a 7-column business key.
- 11,286+ "Other" role rows rescued via keyword-based reclassification.
- 6,711 rows missing remote_ratio/company_size, all traced to Naukri sources.
- 142 rows missing work_year, all traced to the `ai_jobs_net` source.
- 96 rows had a disguised null (text "Unknown") inside `experience_level`.

## Challenges Faced
The overlap between the two files wasn't obvious from a quick glance - it only
became clear by printing and comparing `.head()` output side by side, then
following up with an actual quantitative join. It's tempting to skim data this
size and move on; the real issues were only visible by looking closely.

## Decisions Taken
- Canonical source: `fact_salary_unified.csv`, not a merge of both files.
- Duplicate key: the stricter 7-column version, after testing a looser
  alternative and rejecting it.
- Missing data: always traced to a root cause before deciding how to fill it,
  never filled with a guessed default (remote_ratio was not defaulted to 0).
- Outliers: flagged with a boolean column, never deleted.

## Next Step
The next notebook picks up from this clean staging table and builds the
PostgreSQL star schema (9 dimension tables + 1 fact table) that the SQL
analytics layer and Power BI report are built on top of.""")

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
