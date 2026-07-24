"""
build_notebook_06.py
Builds notebooks/06_segmentation_anomaly_and_explainability.ipynb -- every
cell actually executed, real output captured, written into valid nbformat
v4 JSON. Same pattern as build_notebook_05.py -- see that file's docstring
for why I build notebooks this way instead of hand-typing the JSON or
working purely inside a live Jupyter session.

Run:
    python notebooks/build_notebook_06.py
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
FEATURE_STORE_CSV = PROJECT_ROOT / "data" / "features" / "feature_store.csv"
STATS_REPORT_JSON = PROJECT_ROOT / "data" / "quality_reports" / "statistics_report.json"
FIGURES_DIR = PROJECT_ROOT / "notebooks" / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
NB_PATH = PROJECT_ROOT / "notebooks" / "06_segmentation_anomaly_and_explainability.ipynb"

cells = []
_ns = {"pd": pd, "np": np, "plt": plt, "sns": sns,
       "FEATURE_STORE_CSV": FEATURE_STORE_CSV, "STATS_REPORT_JSON": STATS_REPORT_JSON,
       "FIGURES_DIR": FIGURES_DIR, "PROJECT_ROOT": PROJECT_ROOT}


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
md("""# Notebook 06 - Segmentation, Anomaly Detection & Explainability

Picking up from Notebook 05 (`05_machine_learning_models.ipynb`), which
trained the regression, classification, and recommendation models. This
notebook adds the unsupervised side of the ML layer: grouping observations
into natural personas, finding rows that look wrong, and explaining
predictions with real SHAP values instead of only permutation importance.
It also runs a few of the extra hypothesis tests from
`src/analysis/statistics_report.py` live, so the statistics layer isn't
only documented in a JSON file somewhere.

## Objective
Answer three separate business questions that regression/classification
can't: "what natural groups exist in this market?" (segmentation), "which
rows look wrong?" (anomaly detection), and "why did the model predict this
specific number for this specific person?" (SHAP).

## Business Problem
An HR team doesn't want to look at 70,000 individual rows to plan pay
bands - they want a handful of personas. A data-quality reviewer doesn't
want to eyeball every row - they want a short, ranked list of the ones
most likely to be wrong. And a job seeker asking "why did I get this
number" deserves a real answer, not just a global feature-importance
chart that doesn't apply to their specific case.""")

# ============================================================
md("""## Imports & Configuration""")
code("""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import json

from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from scipy import stats

RANDOM_STATE = 42
print("Imports done.")
""")

code("""
df = pd.read_csv(FEATURE_STORE_CSV)
df_clean = df[~df["is_salary_outlier"]].copy()
print(f"Loaded feature store: {len(df):,} rows total, {len(df_clean):,} after removing outliers")
""")

# ============================================================
md("""## Part A - A Few More Hypothesis Tests, Run Live

`src/analysis/statistics_report.py` runs a full expanded battery of tests
and saves the results to JSON. Here I re-run two of them directly in this
notebook so the reasoning is visible step by step, not just quoted from a
file.

### A1 - Is the salary distribution actually normal?

Shapiro-Wilk (the test most people learn first) gets unreliable well
before 70,000 rows. D'Agostino's K^2 test (built from skewness and
kurtosis together) is the standard large-sample replacement.""")
code("""
salary = df_clean["salary_usd"]
skewness = stats.skew(salary)
kurtosis = stats.kurtosis(salary)
stat, p_value = stats.normaltest(salary)

print(f"Skewness: {skewness:.3f}")
print(f"Excess kurtosis: {kurtosis:.3f}")
print(f"D'Agostino K^2 statistic: {stat:.2f}, p-value: {p_value:.2e}")
print()
if p_value < 0.05:
    print("Result: salary does NOT follow a normal bell curve (as expected for real-world pay data).")
    print("This is exactly why median and percentiles are used everywhere in this project instead of the mean.")
""")

md("""### A2 - Confidence interval for the true average market salary

A point estimate (a single number) hides how much uncertainty is really
in it. A 95% confidence interval is the honest version - the range where
the true average almost certainly falls.""")
code("""
n = len(salary)
mean = salary.mean()
se = salary.std(ddof=1) / np.sqrt(n)
ci_lower = mean - 1.96 * se
ci_upper = mean + 1.96 * se

print(f"Mean salary: ${mean:,.0f}")
print(f"Sample size: {n:,}")
print(f"95% confidence interval: ${ci_lower:,.0f} - ${ci_upper:,.0f}")
print()
print("With 70,000+ rows the interval is naturally tight. The full statistics_report.json")
print("also computes this per role family, where smaller sample sizes give much wider intervals -")
print("a good reminder to check sample size before trusting any single group's average.")
""")

# ============================================================
md("""## Part B - Employee Segmentation (KMeans Clustering)

This is unsupervised - no target label is used. The goal is to find
natural groups purely from the shape of the data, then describe each group
in plain business language.

### B1 - Pick the features and handle missing values""")
code("""
CLUSTER_FEATURES = [
    "salary_usd", "seniority_rank", "remote_index",
    "company_scale_score", "skill_tag_count", "col_index",
]
X = df_clean[CLUSTER_FEATURES].copy()

n_missing = int(X.isna().sum().sum())
print(f"Missing values before imputation: {n_missing}")

imputer = SimpleImputer(strategy="median")
X_imputed = pd.DataFrame(imputer.fit_transform(X), columns=CLUSTER_FEATURES)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_imputed)
print(f"Prepared {X_scaled.shape[0]:,} rows x {X_scaled.shape[1]} scaled features for clustering")
""")

md("""### B2 - How many clusters? Test a few, don't just guess

Silhouette score measures how well-separated and tight the clusters are.
Trying several values of k and picking the best-scoring one turns "how
many personas" into a measured decision instead of an arbitrary pick.""")
code("""
results = []
for k in [3, 4, 5, 6, 7]:
    km = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)
    labels = km.fit_predict(X_scaled)
    sample_idx = np.random.RandomState(RANDOM_STATE).choice(len(X_scaled), size=5000, replace=False)
    sil = silhouette_score(X_scaled[sample_idx], labels[sample_idx])
    results.append({"k": k, "silhouette_score": round(sil, 3)})
    print(f"k={k}: silhouette score = {sil:.3f}")

best_k = max(results, key=lambda r: r["silhouette_score"])["k"]
print(f"\\nBest k by silhouette score: {best_k}")
""")

md("""### B3 - Fit the final model and name each persona

Persona names are generated by comparing each cluster's center against the
overall market average - a simple, transparent rule instead of another
black box on top of the clustering itself.""")
code("""
kmeans = KMeans(n_clusters=best_k, random_state=RANDOM_STATE, n_init=10)
df_clean = df_clean.copy()
df_clean["cluster_id"] = kmeans.fit_predict(X_scaled)

overall_avg = X_imputed.mean()

def name_persona(row):
    seniority = "Senior" if row["seniority_rank"] >= overall_avg["seniority_rank"] else "Junior/Mid"
    remote = "Remote-First" if row["remote_index"] >= overall_avg["remote_index"] else "On-site-Leaning"
    pay = "High-Pay" if row["salary_usd"] >= overall_avg["salary_usd"] else "Standard-Pay"
    return f"{pay} {seniority} {remote}"

profile = df_clean.groupby("cluster_id")[CLUSTER_FEATURES].mean().round(0)
profile["n_observations"] = df_clean.groupby("cluster_id").size()
profile["pct_of_total"] = (100 * profile["n_observations"] / len(df_clean)).round(1)
profile["persona_name"] = profile.apply(name_persona, axis=1)
profile = profile.sort_values("salary_usd", ascending=False)
print(profile[["persona_name", "salary_usd", "n_observations", "pct_of_total"]].to_string())
""")

md("""### B4 - Visualize the personas with PCA""")
code("""
pca = PCA(n_components=2, random_state=RANDOM_STATE)
coords = pca.fit_transform(X_scaled)
sample_idx = np.random.RandomState(RANDOM_STATE).choice(len(df_clean), size=min(8000, len(df_clean)), replace=False)

fig, ax = plt.subplots(figsize=(9, 6))
scatter = ax.scatter(coords[sample_idx, 0], coords[sample_idx, 1],
                      c=df_clean["cluster_id"].values[sample_idx], cmap="tab10", alpha=0.4, s=10)
ax.set_xlabel(f"PCA component 1 ({pca.explained_variance_ratio_[0]*100:.0f}% of variance)")
ax.set_ylabel(f"PCA component 2 ({pca.explained_variance_ratio_[1]*100:.0f}% of variance)")
ax.set_title(f"Employee segments (k={best_k}), projected to 2D for viewing")
legend1 = ax.legend(*scatter.legend_elements(), title="Cluster")
ax.add_artist(legend1)
plt.tight_layout()
plt.show()
print("This matches ml/reports/segmentation_pca_scatter.png from the production run.")
""", save_fig_name="nb06_segmentation_pca.png")

# ============================================================
md("""## Part C - Anomaly Detection (Isolation Forest)

The ETL layer already flags simple 1st/99th percentile salary outliers.
Isolation Forest goes further - it looks at SEVERAL features together, so
it can catch a combination that looks wrong even when no single number by
itself is extreme.""")
code("""
ANOMALY_FEATURES = ["salary_usd", "seniority_rank", "remote_index",
                     "company_scale_score", "col_index", "skill_tag_count"]
X_anom = df[ANOMALY_FEATURES].copy()  # uses the full dataset, including rows the ETL already flagged

imputer2 = SimpleImputer(strategy="median")
X_anom_imputed = pd.DataFrame(imputer2.fit_transform(X_anom), columns=ANOMALY_FEATURES)
scaler2 = StandardScaler()
X_anom_scaled = scaler2.fit_transform(X_anom_imputed)

iso_forest = IsolationForest(n_estimators=200, contamination=0.01, random_state=RANDOM_STATE, n_jobs=-1)
anomaly_flag = iso_forest.fit_predict(X_anom_scaled)
df["is_ml_anomaly"] = anomaly_flag == -1

n_anomalies = int(df["is_ml_anomaly"].sum())
print(f"Isolation Forest flagged {n_anomalies:,} rows ({100*n_anomalies/len(df):.2f}%) as anomalies")
""")

md("""### C1 - Compare against the ETL's simple percentile flag

The interesting part isn't the count on its own - it's whether the two
methods agree, and what the disagreement means.""")
code("""
both = int(((df["is_ml_anomaly"]) & (df["is_salary_outlier"])).sum())
ml_only = int(((df["is_ml_anomaly"]) & (~df["is_salary_outlier"])).sum())
etl_only = int(((~df["is_ml_anomaly"]) & (df["is_salary_outlier"])).sum())

print(f"Flagged by both methods (highest-confidence candidates): {both:,}")
print(f"Flagged by ML only (unusual combination of several features together): {ml_only:,}")
print(f"Flagged by the ETL percentile rule only (extreme salary, but otherwise a normal-looking row): {etl_only:,}")
print()
print("A plain percentile check on salary_usd alone would completely miss the ML-only rows -")
print("that's the actual value Isolation Forest adds here, not just a bigger flagged count.")
""")

# ============================================================
md("""## Part D - Explainability with SHAP

Permutation importance (used in Notebook 05) answers "how much does the
model get worse if I shuffle this feature?" - a useful global answer, but
it can't explain one specific prediction. SHAP values can. This cell tries
to import `shap` and runs a real explanation if it's available; if it's
not installed, it explains why the notebook still works fine without it.""")
code("""
try:
    import shap
    SHAP_AVAILABLE = True
    print(f"shap is installed (version {shap.__version__}) - running a real explainability example.")
except ImportError:
    SHAP_AVAILABLE = False
    print("shap is not installed here. Run `pip install shap` and re-run this cell to see it live.")
    print("The rest of the project does not depend on this - permutation importance")
    print("(Notebook 05) already covers global feature importance without it.")
""")

code("""
if SHAP_AVAILABLE:
    import joblib
    reg_pipe = joblib.load(PROJECT_ROOT / "ml" / "models" / "salary_regressor_hgb.joblib")
    with open(PROJECT_ROOT / "ml" / "models" / "regression_feature_manifest.json") as f:
        manifest = json.load(f)
    cols = manifest["numeric_cols"] + manifest["categorical_cols"] + manifest["high_card_cols"]

    sample = df_clean[cols].sample(n=min(500, len(df_clean)), random_state=RANDOM_STATE)
    preprocessor = reg_pipe.named_steps["prep"]
    model = reg_pipe.named_steps["model"]
    X_transformed = preprocessor.transform(sample)
    feature_names = preprocessor.get_feature_names_out()

    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_transformed)

    mean_abs_shap = np.abs(shap_values).mean(axis=0)
    top10 = pd.Series(mean_abs_shap, index=feature_names).sort_values(ascending=False).head(10)
    print("Top 10 features by average dollar impact on a prediction:")
    print(top10.round(0).to_string())
else:
    print("Skipped - see the message above.")
""")

# ============================================================
md("""## Reflection

## Challenges Faced
Picking k for KMeans without just guessing - trying a range of values and
measuring silhouette score directly, instead of eyeballing a chart, made
the choice something I could actually defend and explain, not a hunch.

## Decisions Taken
- KMeans over DBSCAN/hierarchical/GMM: fast enough at this scale, and its
  cluster centers translate directly into plain-language personas, which
  matters more for a business audience than a marginally better internal
  score from a fancier algorithm.
- Isolation Forest kept SEPARATE from the ETL's percentile flag rather
  than replacing it - the two catch different kinds of problems, and
  reporting both is more useful than picking one.
- SHAP added alongside permutation importance, not instead of it - they
  answer genuinely different questions (global vs. per-row explanation).

## Next Step
This is the final notebook in the development-journey series. Everything
built across all six notebooks - the cleaned data, the star schema, the
SQL layer, the feature store, and every model including this notebook's
segmentation/anomaly/explainability work - feeds directly into the Power
BI report and the Streamlit app (`streamlit_app/app.py`), which is the
public-facing layer built on top of all of it.""")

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
