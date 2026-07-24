"""
04_employee_segmentation.py
ML LAYER -- Employee Segmentation (unsupervised)

Groups salary observations into a small number of natural "personas" using
KMeans clustering, purely from the DATA'S shape -- no target label is used
here (this is unsupervised, unlike the regression/classification models).

Business use: instead of an HR or recruitment team looking at 70,000+
individual rows, they can look at a handful of personas, e.g. "Senior
On-site Leaders", "Remote Mid-Career Specialists", "Entry-Level Builders" --
and design pay bands, hiring plans, or retention offers per persona instead
of per person.

WHY KMeans and not something fancier (DBSCAN, hierarchical, GMM): KMeans is
the standard first choice for numeric, roughly-continuous business features
like these, it's fast enough to run on 70K+ rows, and cluster centers are
easy to translate into plain-language personas -- which matters more here
than squeezing out a marginally better silhouette score. That tradeoff is
a deliberate choice, not an oversight, and it is written here on purpose so
it is easy to repeat in an interview.

Run:
    python ml/04_employee_segmentation.py
"""

import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.impute import SimpleImputer

sys.path.append(str(Path(__file__).resolve().parents[1]))
from ml.ml_utils import load_feature_store
from src.etl.utils.logger import get_logger

log = get_logger("employee_segmentation")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
REPORTS_DIR = PROJECT_ROOT / "ml" / "reports"
RANDOM_STATE = 42

# Numeric features that describe a person's MARKET POSITION rather than raw
# identity -- these are the columns clustering actually groups on.
CLUSTER_FEATURES = [
    "salary_usd", "seniority_rank", "remote_index",
    "company_scale_score", "skill_tag_count", "col_index",
]
K_CANDIDATES = [3, 4, 5, 6, 7]


def choose_k(X_scaled) -> tuple[int, pd.DataFrame]:
    """Tries a handful of k values and picks the one with the best silhouette
    score -- this makes 'why 5 clusters and not 4' an answerable, measured
    decision instead of a guess."""
    rows = []
    for k in K_CANDIDATES:
        km = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)
        labels = km.fit_predict(X_scaled)
        # silhouette_score is O(n^2) -- sample for speed on 70K+ rows, this
        # is standard practice and does not change which k wins in practice
        sample_idx = np.random.RandomState(RANDOM_STATE).choice(len(X_scaled), size=5000, replace=False)
        sil = silhouette_score(X_scaled[sample_idx], labels[sample_idx])
        rows.append({"k": k, "inertia": km.inertia_, "silhouette_score": sil})
        log.info(f"k={k}: inertia={km.inertia_:,.0f}  silhouette={sil:.3f}")
    scores_df = pd.DataFrame(rows)
    best_k = int(scores_df.loc[scores_df["silhouette_score"].idxmax(), "k"])
    return best_k, scores_df


def name_persona(row: pd.Series, overall: pd.Series) -> str:
    """Turns cluster-center numbers into a plain-English persona name by
    comparing each center against the overall dataset average. This is a
    simple rule-based labeller on purpose -- it keeps the naming logic
    fully transparent and easy to explain, instead of another black box
    sitting on top of the clustering."""
    seniority_word = "Senior" if row["seniority_rank"] >= overall["seniority_rank"] else "Junior/Mid"
    remote_word = "Remote-First" if row["remote_index"] >= overall["remote_index"] else "On-site-Leaning"
    pay_word = "High-Pay" if row["salary_usd"] >= overall["salary_usd"] else "Standard-Pay"
    company_word = "Big-Company" if row["company_scale_score"] >= overall["company_scale_score"] else "Small-Company"
    return f"{pay_word} {seniority_word} {remote_word} ({company_word})"


def main():
    log.info("=== ML LAYER: Employee Segmentation started ===")
    df = load_feature_store(drop_outliers=True)
    X = df[CLUSTER_FEATURES].copy()

    # seniority_rank has a handful of nulls (unknown experience_level rows,
    # noted in the DDL comment on fact_salary.experience_key) -- median-fill
    # them so KMeans (which needs fully numeric, non-null input) doesn't
    # silently drop those rows and lose data
    n_missing = int(X.isna().sum().sum())
    if n_missing > 0:
        log.info(f"Median-imputing {n_missing} missing values before clustering "
                 f"(mostly seniority_rank -- rows with unknown experience_level)")
    imputer = SimpleImputer(strategy="median")
    X_imputed = pd.DataFrame(imputer.fit_transform(X), columns=CLUSTER_FEATURES, index=X.index)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imputed)

    best_k, scores_df = choose_k(X_scaled)
    scores_df.to_csv(REPORTS_DIR / "segmentation_k_selection.csv", index=False)
    log.info(f"Selected k={best_k} clusters (best silhouette score)")

    kmeans = KMeans(n_clusters=best_k, random_state=RANDOM_STATE, n_init=10)
    df["cluster_id"] = kmeans.fit_predict(X_scaled)

    # ---- Cluster profile: average of each raw feature per cluster ----
    overall_avg = X_imputed.mean()
    cluster_profile = df.groupby("cluster_id")[CLUSTER_FEATURES].mean().round(1)
    cluster_profile["n_observations"] = df.groupby("cluster_id").size()
    cluster_profile["pct_of_total"] = (100 * cluster_profile["n_observations"] / len(df)).round(1)
    cluster_profile["persona_name"] = cluster_profile.apply(lambda r: name_persona(r, overall_avg), axis=1)

    # Most common role_family and country per cluster, for a richer persona description
    top_role = df.groupby("cluster_id")["role_family"].agg(lambda s: s.value_counts().idxmax())
    top_region = df.groupby("cluster_id")["region"].agg(lambda s: s.value_counts().idxmax())
    cluster_profile["most_common_role_family"] = top_role
    cluster_profile["most_common_region"] = top_region

    cluster_profile = cluster_profile.sort_values("salary_usd", ascending=False)
    cluster_profile.to_csv(REPORTS_DIR / "segmentation_cluster_profiles.csv")
    log.info(f"Cluster profiles:\n{cluster_profile.to_string()}")

    # ---- PCA down to 2D purely for a human-readable scatter plot ----
    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    coords = pca.fit_transform(X_scaled)
    plot_sample_idx = np.random.RandomState(RANDOM_STATE).choice(len(df), size=min(8000, len(df)), replace=False)

    fig, ax = plt.subplots(figsize=(9, 7))
    scatter = ax.scatter(
        coords[plot_sample_idx, 0], coords[plot_sample_idx, 1],
        c=df["cluster_id"].values[plot_sample_idx], cmap="tab10", alpha=0.4, s=10
    )
    ax.set_xlabel(f"PCA component 1 ({pca.explained_variance_ratio_[0]*100:.0f}% of variance)")
    ax.set_ylabel(f"PCA component 2 ({pca.explained_variance_ratio_[1]*100:.0f}% of variance)")
    ax.set_title(f"Employee segments (k={best_k}), projected to 2D for viewing")
    legend1 = ax.legend(*scatter.legend_elements(), title="Cluster", loc="best")
    ax.add_artist(legend1)
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "segmentation_pca_scatter.png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    log.info(f"Saved segmentation scatter plot -> {REPORTS_DIR / 'segmentation_pca_scatter.png'}")

    # ---- Persist model + scaler so new observations can be assigned a
    # segment later without retraining (deployment-ready) ----
    joblib.dump({"imputer": imputer, "scaler": scaler, "kmeans": kmeans, "features": CLUSTER_FEATURES},
                MODELS_DIR / "segmentation_pipeline.joblib")
    log.info(f"Saved segmentation model -> {MODELS_DIR / 'segmentation_pipeline.joblib'}")

    business_summary = {
        "k_selected": best_k,
        "personas": cluster_profile[["persona_name", "n_observations", "pct_of_total",
                                      "salary_usd", "most_common_role_family", "most_common_region"]]
        .reset_index().to_dict(orient="records"),
        "business_recommendation": (
            "Use these personas instead of the full 70K+ row dataset when planning pay "
            "bands, retention budgets, or hiring campaigns -- design one plan per persona "
            "rather than one plan per person. Re-run this script whenever a new data load "
            "lands so persona boundaries stay current."
        ),
    }
    with open(REPORTS_DIR / "segmentation_business_summary.json", "w") as f:
        json.dump(business_summary, f, indent=2, default=str)

    log.info("=== ML LAYER: Employee Segmentation complete ===")
    return cluster_profile


if __name__ == "__main__":
    main()
