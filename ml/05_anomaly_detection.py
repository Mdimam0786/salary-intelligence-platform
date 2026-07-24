"""
05_anomaly_detection.py
ML LAYER -- Anomaly Detection

The ETL layer already flags simple 1st/99th percentile PRICE outliers
(`is_salary_outlier` in fact_salary, see docs/data_dictionary.md). That flag
only looks at salary_usd on its own. This script goes further: it uses
Isolation Forest to flag rows that look unusual across SEVERAL features
TOGETHER (salary, seniority, remote setup, company size, region cost of
living) even if the salary number alone is not extreme.

Example of the difference: a $180,000 salary is not extreme on its own, but
a $180,000 Entry-level, fully-remote salary in a country with a low
cost-of-living index IS an unusual combination -- Isolation Forest can catch
that pattern; a plain percentile check on salary_usd cannot.

Business use: a short list like this is exactly what a data-quality analyst
or a fraud/compliance reviewer wants -- not every unusual row is a mistake,
but every mistake usually looks unusual, so this list is where a human
should look first.

Run:
    python ml/05_anomaly_detection.py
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

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.decomposition import PCA

sys.path.append(str(Path(__file__).resolve().parents[1]))
from ml.ml_utils import load_feature_store
from src.etl.utils.logger import get_logger

log = get_logger("anomaly_detection")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
REPORTS_DIR = PROJECT_ROOT / "ml" / "reports"
RANDOM_STATE = 42

ANOMALY_FEATURES = [
    "salary_usd", "seniority_rank", "remote_index",
    "company_scale_score", "col_index", "skill_tag_count",
]
# Same 1% contamination rate the ETL layer already uses for its own
# percentile-based flag (docs/data_dictionary.md) -- kept consistent on
# purpose so the two methods are comparable apples-to-apples
CONTAMINATION = 0.01


def main():
    log.info("=== ML LAYER: Anomaly Detection started ===")
    # NOTE: unlike the other ML scripts, this one deliberately does NOT drop
    # rows already flagged is_salary_outlier -- the whole point is to see
    # whether Isolation Forest agrees with, disagrees with, or goes beyond
    # that existing simple flag.
    df = load_feature_store(drop_outliers=False)
    X = df[ANOMALY_FEATURES].copy()

    n_missing = int(X.isna().sum().sum())
    if n_missing > 0:
        log.info(f"Median-imputing {n_missing} missing values before anomaly detection")
    imputer = SimpleImputer(strategy="median")
    X_imputed = pd.DataFrame(imputer.fit_transform(X), columns=ANOMALY_FEATURES, index=X.index)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imputed)

    iso_forest = IsolationForest(
        n_estimators=200, contamination=CONTAMINATION,
        random_state=RANDOM_STATE, n_jobs=-1,
    )
    df["anomaly_flag"] = iso_forest.fit_predict(X_scaled)  # -1 = anomaly, 1 = normal
    df["anomaly_score"] = iso_forest.decision_function(X_scaled)  # lower = more anomalous
    df["is_ml_anomaly"] = df["anomaly_flag"] == -1

    n_anomalies = int(df["is_ml_anomaly"].sum())
    log.info(f"Isolation Forest flagged {n_anomalies:,} rows ({100*n_anomalies/len(df):.2f}%) as anomalies")

    # ---- Compare against the ETL's existing simple percentile flag ----
    agree_both = int(((df["is_ml_anomaly"]) & (df["is_salary_outlier"])).sum())
    ml_only = int(((df["is_ml_anomaly"]) & (~df["is_salary_outlier"])).sum())
    etl_only = int(((~df["is_ml_anomaly"]) & (df["is_salary_outlier"])).sum())
    comparison = {
        "flagged_by_both_methods": agree_both,
        "flagged_by_ml_only_multivariate_pattern": ml_only,
        "flagged_by_etl_percentile_only": etl_only,
        "plain_language": (
            f"{agree_both:,} rows were flagged by both methods -- these are the highest-"
            f"confidence data-quality candidates. {ml_only:,} rows look unusual only when "
            f"several features are considered together (the case a single-column percentile "
            f"check cannot catch). {etl_only:,} rows have an extreme salary number on their "
            f"own but otherwise look like a normal combination of features -- e.g. a genuinely "
            f"very senior, very large-company role, which is unusual in dollar terms but not "
            f"structurally suspicious."
        ),
    }
    log.info(comparison["plain_language"])

    # ---- Save the actual anomaly rows for a human reviewer ----
    review_cols = ["fact_id" if "fact_id" in df.columns else "record_id", "job_title_raw", "role_family",
                    "country", "experience_level", "company_size", "remote_status",
                    "salary_usd", "is_salary_outlier", "anomaly_score"]
    review_cols = [c for c in review_cols if c in df.columns]
    top_anomalies = df[df["is_ml_anomaly"]].sort_values("anomaly_score").head(50)[review_cols]
    top_anomalies.to_csv(REPORTS_DIR / "anomaly_detection_top_rows.csv", index=False)
    log.info(f"Saved top 50 anomalies for review -> {REPORTS_DIR / 'anomaly_detection_top_rows.csv'}")

    # ---- Visual: PCA scatter with anomalies highlighted ----
    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    coords = pca.fit_transform(X_scaled)
    sample_idx = np.random.RandomState(RANDOM_STATE).choice(len(df), size=min(8000, len(df)), replace=False)

    fig, ax = plt.subplots(figsize=(9, 7))
    normal_mask = ~df["is_ml_anomaly"].values[sample_idx]
    anomaly_mask = df["is_ml_anomaly"].values[sample_idx]
    ax.scatter(coords[sample_idx][normal_mask, 0], coords[sample_idx][normal_mask, 1],
               s=8, alpha=0.25, color="#4C72B0", label="Normal")
    ax.scatter(coords[sample_idx][anomaly_mask, 0], coords[sample_idx][anomaly_mask, 1],
               s=22, alpha=0.9, color="#C44E52", label="Flagged anomaly")
    ax.set_xlabel(f"PCA component 1 ({pca.explained_variance_ratio_[0]*100:.0f}% of variance)")
    ax.set_ylabel(f"PCA component 2 ({pca.explained_variance_ratio_[1]*100:.0f}% of variance)")
    ax.set_title("Isolation Forest anomalies, projected to 2D for viewing")
    ax.legend()
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "anomaly_detection_pca_scatter.png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    log.info(f"Saved anomaly scatter plot -> {REPORTS_DIR / 'anomaly_detection_pca_scatter.png'}")

    # ---- Persist model for deployment (score a brand-new row later) ----
    joblib.dump({"imputer": imputer, "scaler": scaler, "iso_forest": iso_forest, "features": ANOMALY_FEATURES},
                MODELS_DIR / "anomaly_detection_pipeline.joblib")
    log.info(f"Saved anomaly detection model -> {MODELS_DIR / 'anomaly_detection_pipeline.joblib'}")

    report = {
        "contamination_rate": CONTAMINATION,
        "n_rows_scored": len(df),
        "n_anomalies_flagged": n_anomalies,
        "comparison_with_etl_flag": comparison,
    }
    with open(REPORTS_DIR / "anomaly_detection_report.json", "w") as f:
        json.dump(report, f, indent=2, default=str)

    log.info("=== ML LAYER: Anomaly Detection complete ===")
    return report


if __name__ == "__main__":
    main()
