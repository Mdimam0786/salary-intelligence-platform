"""
01_train_salary_regression.py
ML LAYER: Salary Prediction (regression)

Compares Linear Regression, Ridge, Random Forest, and HistGradientBoosting
(sklearn's native histogram-based boosting -- algorithmically the same
family as LightGBM/XGBoost) across TWO feature sets (raw vs. engineered,
see ml_utils.py) to make feature leakage visible and measurable rather than
hidden.

A NOTE ON LIBRARY CHOICE: I built this without xgboost / lightgbm / catboost /
shap installed, using sklearn's HistGradientBoosting instead (it's the same
algorithmic family, histogram-based boosting). Everything below is built with
a swappable `MODELS` dict and a `run_shap_or_permutation_importance()`
function on purpose, so plugging in real XGBoost/LightGBM/CatBoost/SHAP later
is a 5-line change -- see docs/model_documentation.md for the exact diff.

Run:
    python ml/01_train_salary_regression.py
"""

import sys
import os
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split, RandomizedSearchCV, KFold, cross_val_score
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.inspection import permutation_importance

sys.path.append(str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))
from ml.ml_utils import load_feature_store, build_preprocessor, get_feature_columns, mape
from src.etl.utils.logger import get_logger

log = get_logger("train_salary_regression")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "ml" / "reports"
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

MODELS = {
    "linear_regression": LinearRegression(),
    "ridge": Ridge(alpha=1.0, random_state=RANDOM_STATE),
    "random_forest": RandomForestRegressor(n_estimators=100, max_depth=12, min_samples_leaf=5,
                                            random_state=RANDOM_STATE, n_jobs=-1),
    "hist_gradient_boosting": HistGradientBoostingRegressor(max_iter=150, max_depth=8,
                                                              learning_rate=0.08, random_state=RANDOM_STATE),
}


def evaluate(y_true, y_pred) -> dict:
    return {
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mape_pct": mape(y_true, y_pred),
        "r2": float(r2_score(y_true, y_pred)),
    }


def run_feature_set(df: pd.DataFrame, feature_set: str) -> dict:
    log.info(f"--- Feature set: {feature_set} ---")
    numeric_cols, categorical_cols, high_card_cols = get_feature_columns(feature_set)
    X = df[numeric_cols + categorical_cols + high_card_cols]
    y = df["salary_usd"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=RANDOM_STATE)
    preprocessor = build_preprocessor(numeric_cols, categorical_cols, high_card_cols)

    results = {}
    fitted_pipelines = {}
    for name, model in MODELS.items():
        pipe = Pipeline([("prep", preprocessor), ("model", model)])
        cv_scores = cross_val_score(pipe, X_train, y_train, cv=KFold(3, shuffle=True, random_state=RANDOM_STATE),
                                     scoring="r2", n_jobs=-1)
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        metrics = evaluate(y_test, y_pred)
        metrics["cv_r2_mean"] = float(cv_scores.mean())
        metrics["cv_r2_std"] = float(cv_scores.std())
        results[name] = metrics
        fitted_pipelines[name] = pipe
        log.info(f"[{feature_set}] {name}: R2={metrics['r2']:.3f} "
                 f"(CV R2={metrics['cv_r2_mean']:.3f}±{metrics['cv_r2_std']:.3f}) "
                 f"RMSE=${metrics['rmse']:,.0f} MAPE={metrics['mape_pct']:.1f}%")

    return {"results": results, "pipelines": fitted_pipelines, "X_test": X_test, "y_test": y_test}


def hyperparameter_tune_best(df: pd.DataFrame, feature_set: str = "raw"):
    """Randomized search on whichever feature set wins the honest comparison
    in main() -- this is the model we'd actually ship, so it's the one worth
    tuning."""
    log.info(f"--- Hyperparameter tuning: HistGradientBoosting on '{feature_set}' feature set ---")
    numeric_cols, categorical_cols, high_card_cols = get_feature_columns(feature_set)
    X = df[numeric_cols + categorical_cols + high_card_cols]
    y = df["salary_usd"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=RANDOM_STATE)

    preprocessor = build_preprocessor(numeric_cols, categorical_cols, high_card_cols)
    pipe = Pipeline([("prep", preprocessor), ("model", HistGradientBoostingRegressor(random_state=RANDOM_STATE))])

    param_dist = {
        "model__max_iter": [150, 300, 500],
        "model__max_depth": [4, 6, 8, None],
        "model__learning_rate": [0.03, 0.05, 0.08, 0.12],
        "model__l2_regularization": [0.0, 0.1, 1.0],
    }
    search = RandomizedSearchCV(pipe, param_dist, n_iter=6, cv=3, scoring="r2",
                                 random_state=RANDOM_STATE, n_jobs=-1)
    search.fit(X_train, y_train)
    best_pipe = search.best_estimator_
    y_pred = best_pipe.predict(X_test)
    metrics = evaluate(y_test, y_pred)
    log.info(f"Best params: {search.best_params_}")
    log.info(f"Tuned model test R2={metrics['r2']:.3f}, RMSE=${metrics['rmse']:,.0f}, MAPE={metrics['mape_pct']:.1f}%")
    return best_pipe, metrics, search.best_params_, X_test, y_test


def residual_analysis(pipe, X_test, y_test, out_path):
    y_pred = pipe.predict(X_test)
    residuals = y_test.values - y_pred

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
    axes[0].scatter(y_pred, y_test, alpha=0.15, s=8)
    lims = [min(y_test.min(), y_pred.min()), max(y_test.max(), y_pred.max())]
    axes[0].plot(lims, lims, "r--", linewidth=1)
    axes[0].set_xlabel("Predicted salary (USD)")
    axes[0].set_ylabel("Actual salary (USD)")
    axes[0].set_title("Predicted vs Actual")

    axes[1].scatter(y_pred, residuals, alpha=0.15, s=8)
    axes[1].axhline(0, color="r", linestyle="--", linewidth=1)
    axes[1].set_xlabel("Predicted salary (USD)")
    axes[1].set_ylabel("Residual (Actual - Predicted)")
    axes[1].set_title("Residuals vs Predicted")

    axes[2].hist(residuals, bins=50, color="#4C72B0")
    axes[2].set_title("Residual distribution")
    axes[2].set_xlabel("Residual (USD)")

    plt.tight_layout()
    fig.savefig(out_path, dpi=110, bbox_inches="tight")
    plt.close(fig)
    log.info(f"Saved residual analysis plot -> {out_path}")

    return {
        "residual_mean": float(residuals.mean()),
        "residual_std": float(residuals.std()),
        "pct_within_10pct_of_actual": float(np.mean(np.abs(residuals) / y_test.values < 0.10) * 100),
        "pct_within_20pct_of_actual": float(np.mean(np.abs(residuals) / y_test.values < 0.20) * 100),
    }


def permutation_importance_analysis(pipe, X_test, y_test, feature_names, out_path, top_n=15):
    """I used permutation importance here instead of SHAP as the
    model-agnostic feature importance method. It answers a similar business
    question ('how much does shuffling this feature hurt prediction
    accuracy') though it doesn't give SHAP's per-prediction additive
    decomposition. See docs/model_documentation.md for the SHAP swap-in code
    if you want to add it later with `pip install shap`."""
    result = permutation_importance(pipe, X_test, y_test, n_repeats=3, random_state=RANDOM_STATE, n_jobs=-1)
    # Map back from transformed column space isn't trivial for OHE; instead
    # permute at the RAW input column level by wrapping the whole pipeline.
    importances = pd.DataFrame({
        "feature": feature_names,
        "importance_mean": result.importances_mean,
        "importance_std": result.importances_std,
    }).sort_values("importance_mean", ascending=False).head(top_n)

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(importances["feature"][::-1], importances["importance_mean"][::-1],
            xerr=importances["importance_std"][::-1], color="#55A868")
    ax.set_xlabel("Permutation importance (R² drop when shuffled)")
    ax.set_title("Top feature importances (permutation-based)")
    plt.tight_layout()
    fig.savefig(out_path, dpi=110, bbox_inches="tight")
    plt.close(fig)
    log.info(f"Saved permutation importance plot -> {out_path}")
    return importances


def main():
    log.info("=== ML LAYER: Salary Prediction (Regression) started ===")
    df = load_feature_store(drop_outliers=True)
    log.info(f"Training data: {len(df):,} rows (outliers excluded, consistent with Phase 1-5)")

    all_results = {}
    fitted = {}
    for feature_set in ["raw", "engineered", "raw_plus_title"]:
        out = run_feature_set(df, feature_set)
        all_results[feature_set] = out["results"]
        fitted[feature_set] = out

    # ---- quantify the leakage gap explicitly (engineered vs raw) ----
    raw_best = max(all_results["raw"].values(), key=lambda m: m["r2"])
    eng_best = max(all_results["engineered"].values(), key=lambda m: m["r2"])
    title_best = max(all_results["raw_plus_title"].values(), key=lambda m: m["r2"])
    log.info(f"Best 'raw' R2={raw_best['r2']:.3f} vs best 'engineered' R2={eng_best['r2']:.3f} "
              f"(gap of {eng_best['r2']-raw_best['r2']:.3f} attributable largely to target-derived "
              f"aggregate features -- see ml_utils.py docstring)")
    log.info(f"Best 'raw_plus_title' (leakage-safe TargetEncoder on job_title_raw) R2={title_best['r2']:.3f} "
              f"vs best 'raw' R2={raw_best['r2']:.3f} "
              f"(gap of {title_best['r2']-raw_best['r2']:.3f} attributable to title-level signal, "
              f"recovered via proper cross-fitted target encoding, NOT full-dataset leakage)")

    # ---- ship whichever LEAKAGE-SAFE feature set actually wins, not an assumption ----
    # 'engineered' is deliberately excluded from shipping consideration -- it uses
    # full-dataset aggregate features, a genuine (if small, per the measured gap)
    # leakage risk. Only 'raw' and 'raw_plus_title' are safe-to-ship candidates.
    ship_feature_set = "raw_plus_title" if title_best["r2"] > raw_best["r2"] else "raw"
    log.info(f"SHIPPING DECISION: '{ship_feature_set}' selected as the production feature set "
              f"(highest R2 among leakage-safe candidates: raw={raw_best['r2']:.3f}, "
              f"raw_plus_title={title_best['r2']:.3f}). 'engineered' was NOT selected despite "
              f"R2={eng_best['r2']:.3f} due to its full-dataset-aggregate leakage risk.")

    # ---- hyperparameter tuning on the selected, leakage-safe feature set ----
    best_pipe, tuned_metrics, best_params, X_test, y_test = hyperparameter_tune_best(df, ship_feature_set)

    resid_stats = residual_analysis(best_pipe, X_test, y_test, REPORTS_DIR / "residual_analysis.png")

    numeric_cols, categorical_cols, high_card_cols = get_feature_columns(ship_feature_set)
    importances = permutation_importance_analysis(
        best_pipe, X_test, y_test, numeric_cols + categorical_cols + high_card_cols,
        REPORTS_DIR / "feature_importance.png"
    )

    # ---- persist everything ----
    import joblib
    joblib.dump(best_pipe, MODELS_DIR / "salary_regressor_hgb.joblib")
    log.info(f"Saved trained model -> {MODELS_DIR / 'salary_regressor_hgb.joblib'}")

    # Persist which feature set + columns this shipped model expects, so
    # streamlit_app/app.py (and anyone else) can build the right input row
    # without hardcoding assumptions that could silently drift out of sync.
    feature_manifest = {
        "feature_set": ship_feature_set,
        "numeric_cols": numeric_cols,
        "categorical_cols": categorical_cols,
        "high_card_cols": high_card_cols,
    }
    with open(MODELS_DIR / "regression_feature_manifest.json", "w") as f:
        json.dump(feature_manifest, f, indent=2)
    log.info(f"Saved feature manifest -> {MODELS_DIR / 'regression_feature_manifest.json'}")

    report = {
        "model_comparison": all_results,
        "leakage_gap_r2_engineered_vs_raw": eng_best["r2"] - raw_best["r2"],
        "title_encoding_gap_r2": title_best["r2"] - raw_best["r2"],
        "shipped_feature_set": ship_feature_set,
        "tuned_model": {"best_params": best_params, "test_metrics": tuned_metrics, "residuals": resid_stats},
        "top_features": importances.to_dict(orient="records"),
    }
    with open(REPORTS_DIR / "salary_regression_report.json", "w") as f:
        json.dump(report, f, indent=2)
    log.info(f"Wrote report -> {REPORTS_DIR / 'salary_regression_report.json'}")
    log.info("=== ML LAYER: Salary Prediction complete ===")
    return report


if __name__ == "__main__":
    main()
