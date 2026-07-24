"""
ml_utils.py
Shared preprocessing + feature-set definitions for all Phase 6 models.

THREE feature sets are defined ON PURPOSE:

  RAW_FEATURES       -- only genuinely independent inputs (title/role,
                        geography, experience, company, remote, year, and
                        the title-keyword tags). Safe to use in production
                        for a NEW, unseen observation.

  ENGINEERED_FEATURES -- adds the Phase 5 aggregate features
                        (skill_premium_score, career_growth_score,
                        demand_score, market_competitiveness_index,
                        market_opportunity_index). These are computed from
                        GROUP AVERAGES OF THE TARGET ITSELF (a form of mean/
                        target encoding) over the *entire* dataset -- not
                        recomputed per cross-validation fold. That means a
                        model trained on them will show inflated performance
                        that will NOT reproduce on genuinely new data, unless
                        these aggregates are regenerated with proper
                        K-fold target encoding in production.

  RAW_PLUS_TITLE      -- raw features + job_title_raw, encoded with
                        scikit-learn's built-in TargetEncoder (cv=5). This is
                        NOT the same leakage risk as ENGINEERED_FEATURES:
                        TargetEncoder internally cross-fits (encodes each
                        training fold using only the OTHER folds' target
                        values), which is the textbook leakage-safe way to
                        target-encode a high-cardinality column, done via a
                        real, validated scikit-learn implementation rather
                        than a naive full-dataset groupby. job_title_raw was
                        previously excluded entirely (4,306 distinct values --
                        too high-cardinality for one-hot encoding), which
                        meant the model never saw title-level signal beyond
                        the coarser role_family grouping. This feature set
                        tests whether that signal is worth recovering.

All three are trained and compared in 01_train_salary_regression.py so any
performance difference between them is measured, not assumed.
"""

from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder
from sklearn.impute import SimpleImputer

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FEATURE_STORE = PROJECT_ROOT / "data" / "features" / "feature_store.csv"

CATEGORICAL_RAW = [
    "role_family", "region", "experience_level", "remote_status",
    "company_size", "employment_type", "measurement_type",
]
NUMERIC_RAW = [
    "seniority_rank", "remote_index", "company_scale_score", "work_year",
    "col_index", "skill_tag_count",
    "has_ml", "has_ai", "has_cloud", "has_bigdata", "has_bi",
    "has_nlp_cv", "has_leadership", "has_architecture", "has_analytics", "has_engineering",
]
ENGINEERED_EXTRA_NUMERIC = [
    "skill_premium_score", "career_growth_score", "demand_score",
    "market_competitiveness_index", "market_opportunity_index",
]
CATEGORICAL_HIGH_CARDINALITY = ["job_title_raw"]


def load_feature_store(drop_outliers: bool = True) -> pd.DataFrame:
    df = pd.read_csv(FEATURE_STORE)
    if drop_outliers:
        df = df[~df["is_salary_outlier"]].copy()
    return df


def build_preprocessor(numeric_cols, categorical_cols, high_card_cols=None) -> ColumnTransformer:
    numeric_pipe = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
    ])
    categorical_pipe = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    transformers = [
        ("num", numeric_pipe, numeric_cols),
        ("cat", categorical_pipe, categorical_cols),
    ]
    if high_card_cols:
        # TargetEncoder cross-fits internally (cv=5): each training fold's
        # encoding is learned from the OTHER folds only, so this is safe to
        # use inside a Pipeline/cross_val_score/RandomizedSearchCV without
        # hand-rolling K-fold logic -- scikit-learn does it for us.
        transformers.append(
            ("title_target_enc", TargetEncoder(smooth="auto", cv=5, random_state=42), high_card_cols)
        )
    return ColumnTransformer(transformers)


def get_feature_columns(feature_set: str):
    """Returns (numeric_cols, categorical_cols, high_card_cols) -- the third
    element is [] for feature sets that don't use target encoding."""
    if feature_set == "raw":
        return NUMERIC_RAW, CATEGORICAL_RAW, []
    elif feature_set == "engineered":
        return NUMERIC_RAW + ENGINEERED_EXTRA_NUMERIC, CATEGORICAL_RAW, []
    elif feature_set == "raw_plus_title":
        return NUMERIC_RAW, CATEGORICAL_RAW, CATEGORICAL_HIGH_CARDINALITY
    raise ValueError("feature_set must be 'raw', 'engineered', or 'raw_plus_title'")


def mape(y_true, y_pred):
    y_true, y_pred = np.array(y_true), np.array(y_pred)
    mask = y_true != 0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)
