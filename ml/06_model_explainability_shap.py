"""
06_model_explainability_shap.py
ML LAYER -- Explainability (SHAP)

01_train_salary_regression.py already ships permutation importance because
it was written back when shap/xgboost/lightgbm were not installed in this
environment (see the docstring at the top of that file, and ml_utils.py).
Now that `pip install shap` is available (see requirements.txt), this file
adds the real thing on top -- it does NOT replace permutation importance,
it sits next to it, because the two answer slightly different questions:

  Permutation importance -- "how much worse does the model get if I shuffle
  this feature?" (global, model-agnostic, cheap)

  SHAP values -- "for THIS ONE prediction, how many dollars did each
  feature push the prediction up or down, starting from the average
  prediction?" (both global AND per-row, model-specific but exact for
  tree models like HistGradientBoostingRegressor)

This loads the model that 01_train_salary_regression.py already trained
and saved (salary_regressor_hgb.joblib) -- it does not retrain anything.

Run:
    python ml/06_model_explainability_shap.py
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

sys.path.append(str(Path(__file__).resolve().parents[1]))
from ml.ml_utils import load_feature_store, get_feature_columns
from src.etl.utils.logger import get_logger

log = get_logger("model_explainability_shap")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
REPORTS_DIR = PROJECT_ROOT / "ml" / "reports"
RANDOM_STATE = 42
SAMPLE_SIZE = 2000  # SHAP is slower than permutation importance -- a
                     # representative sample is normal practice and is
                     # called out here rather than silently subsampling


def main():
    log.info("=== ML LAYER: Explainability (SHAP) started ===")

    try:
        import shap
    except ImportError:
        log.warning("shap is not installed (`pip install shap`). Skipping this "
                     "step -- permutation_importance in 01_train_salary_regression.py "
                     "already covers global feature importance without it.")
        return None

    pipe = joblib.load(MODELS_DIR / "salary_regressor_hgb.joblib")
    with open(MODELS_DIR / "regression_feature_manifest.json") as f:
        manifest = json.load(f)

    df = load_feature_store(drop_outliers=True)
    numeric_cols, categorical_cols, high_card_cols = get_feature_columns(manifest["feature_set"])
    all_cols = numeric_cols + categorical_cols + high_card_cols
    X = df[all_cols]

    # Take a random, reproducible sample -- SHAP's exact tree algorithm is
    # still relatively slow on tens of thousands of rows with one-hot columns.
    X_sample = X.sample(n=min(SAMPLE_SIZE, len(X)), random_state=RANDOM_STATE)

    preprocessor = pipe.named_steps["prep"]
    model = pipe.named_steps["model"]

    X_transformed = preprocessor.transform(X_sample)
    feature_names = preprocessor.get_feature_names_out()

    log.info(f"Running SHAP TreeExplainer on {len(X_sample):,} sampled rows, "
             f"{len(feature_names)} transformed features...")
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_transformed)

    # ---- Global importance: mean absolute SHAP value per feature ----
    mean_abs_shap = np.abs(shap_values).mean(axis=0)
    importance_df = pd.DataFrame({
        "feature": feature_names,
        "mean_abs_shap_value_usd": mean_abs_shap,
    }).sort_values("mean_abs_shap_value_usd", ascending=False)
    importance_df.to_csv(REPORTS_DIR / "shap_feature_importance.csv", index=False)
    log.info(f"Top 10 features by mean |SHAP value| (average $ impact on a prediction):\n"
             f"{importance_df.head(10).to_string(index=False)}")

    # ---- Global summary plot (the classic SHAP "beeswarm" chart) ----
    fig = plt.figure(figsize=(9, 7))
    shap.summary_plot(shap_values, X_transformed, feature_names=feature_names,
                       max_display=15, show=False)
    plt.title("SHAP summary -- what pushes a salary prediction up or down")
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "shap_summary_plot.png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    log.info(f"Saved SHAP summary plot -> {REPORTS_DIR / 'shap_summary_plot.png'}")

    # ---- Bar chart version (easier to read for a non-technical audience) ----
    fig, ax = plt.subplots(figsize=(8, 6))
    top15 = importance_df.head(15).iloc[::-1]
    ax.barh(top15["feature"], top15["mean_abs_shap_value_usd"], color="#C44E52")
    ax.set_xlabel("Average impact on predicted salary (USD)")
    ax.set_title("SHAP feature importance (top 15)")
    plt.tight_layout()
    fig.savefig(REPORTS_DIR / "shap_importance_bar.png", dpi=110, bbox_inches="tight")
    plt.close(fig)

    # ---- One worked example: explain a single prediction, dollar by dollar ----
    # This is the piece permutation importance CANNOT give you -- a per-row
    # breakdown, which is exactly what a "why did the model predict this for
    # ME" feature in the Streamlit app needs.
    example_idx = 0
    example_row = X_sample.iloc[[example_idx]]
    example_pred = model.predict(X_transformed[[example_idx]])[0]
    base_value = float(np.mean(explainer.expected_value)) if isinstance(explainer.expected_value, (list, np.ndarray)) \
        else float(explainer.expected_value)
    example_shap = pd.DataFrame({
        "feature": feature_names,
        "shap_value_usd": shap_values[example_idx],
    }).sort_values("shap_value_usd", key=abs, ascending=False).head(10)

    example_explanation = {
        "example_input": example_row.to_dict(orient="records")[0],
        "model_base_value_usd": round(base_value, 0),
        "final_predicted_salary_usd": round(float(example_pred), 0),
        "top_10_contributing_features": example_shap.assign(
            shap_value_usd=example_shap["shap_value_usd"].round(0)
        ).to_dict(orient="records"),
        "plain_language": (
            f"The model starts from an average baseline of about "
            f"${base_value:,.0f} for any observation, then this one "
            f"person's specific features push the prediction up or down "
            f"until it lands at ${example_pred:,.0f}. The table above shows "
            f"which features pushed it up (positive) and which pushed it "
            f"down (negative), in dollar terms, for this exact row."
        ),
    }
    with open(REPORTS_DIR / "shap_example_explanation.json", "w") as f:
        json.dump(example_explanation, f, indent=2, default=str)
    log.info(f"Worked example -- base value ${base_value:,.0f}, "
             f"final prediction ${example_pred:,.0f}. "
             f"Saved -> {REPORTS_DIR / 'shap_example_explanation.json'}")

    log.info("=== ML LAYER: Explainability (SHAP) complete ===")
    return importance_df


if __name__ == "__main__":
    main()
