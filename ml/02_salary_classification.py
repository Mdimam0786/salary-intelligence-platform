"""
02_salary_classification.py
ML LAYER - Salary Classification

Classifies each observation into its `salary_band` (7 classes, from Phase 5
feature engineering) rather than predicting the exact dollar figure. Useful
for the Job Seeker Dashboard ("which bracket am I likely in") where a
bracket is more actionable and less falsely-precise than a point estimate.

Uses the SAME `raw` feature set and preprocessing Pipeline as
01_train_salary_regression.py (via ml_utils.py) so the two models are
directly comparable and neither silently uses different, inconsistent
inputs. `salary_band` is derived FROM `salary_usd` (Phase 5), so the
target-derived "engineered" feature set is deliberately NOT used here either
-- same leakage discipline as the regression model. job_title_raw / target
encoding is also deliberately NOT used here (unlike the regression model) --
TargetEncoder would need to encode against the classification target
(salary_band) independently, and mixing that with the leakage-safe-for-
regression encoding would need its own from-scratch validation; kept simple
and conservative for this model.

IMPROVEMENT PASS: compares UNWEIGHTED vs class_weight="balanced" variants of
every model, since salary_band is severely imbalanced (300K+ is 2.6% of the
data and previously got near-zero recall). The winner is selected by
macro-F1 (which weighs every class equally, including the minority one) --
not accuracy -- and the tradeoff is reported honestly, since balancing
usually trades a little overall accuracy for meaningfully better minority-
class recall, which is the more useful behavior for a real "which bracket
am I in" tool.

Run:
    python ml/02_salary_classification.py
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix, recall_score
from sklearn.preprocessing import LabelEncoder
import joblib

sys.path.append(str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))
from ml.ml_utils import load_feature_store, build_preprocessor, get_feature_columns
from src.etl.utils.logger import get_logger

log = get_logger("ml_salary_classification")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
REPORTS_DIR = PROJECT_ROOT / "ml" / "reports"
RANDOM_STATE = 42

BAND_RANK = {"<50K": 0, "50-75K": 1, "75-100K": 2, "100-150K": 3, "150-200K": 4, "200-300K": 5, "300K+": 6}
MINORITY_CLASS = "300K+"


def main():
    log.info("=== ML LAYER: Salary Classification started ===")
    df = load_feature_store(drop_outliers=True)
    numeric_cols, categorical_cols, _ = get_feature_columns("raw")

    X = df[numeric_cols + categorical_cols]
    y_class_raw = df["salary_band"]
    label_encoder = LabelEncoder()
    y_class = label_encoder.fit_transform(y_class_raw)
    log.info(f"Classes: {list(label_encoder.classes_)}")
    log.info(f"Class distribution:\n{y_class_raw.value_counts()}")
    minority_idx = list(label_encoder.classes_).index(MINORITY_CLASS)

    X_train, X_test, y_train, y_test = train_test_split(X, y_class, test_size=0.2, random_state=RANDOM_STATE)
    preprocessor = build_preprocessor(numeric_cols, categorical_cols)

    models = {
        "LogisticRegression": LogisticRegression(max_iter=1000),
        "LogisticRegression_balanced": LogisticRegression(max_iter=1000, class_weight="balanced"),
        "RandomForestClassifier": RandomForestClassifier(n_estimators=150, max_depth=14, random_state=RANDOM_STATE, n_jobs=-1),
        "RandomForestClassifier_balanced": RandomForestClassifier(n_estimators=150, max_depth=14, random_state=RANDOM_STATE, n_jobs=-1, class_weight="balanced"),
        "HistGradientBoostingClassifier": HistGradientBoostingClassifier(max_iter=150, max_depth=8, random_state=RANDOM_STATE),
        "HistGradientBoostingClassifier_balanced": HistGradientBoostingClassifier(max_iter=150, max_depth=8, random_state=RANDOM_STATE, class_weight="balanced"),
    }

    results = []
    fitted = {}
    for name, model in models.items():
        pipe = Pipeline([("prep", preprocessor), ("model", model)])
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        acc = accuracy_score(y_test, preds)
        f1_macro = f1_score(y_test, preds, average="macro")
        f1_weighted = f1_score(y_test, preds, average="weighted")
        minority_recall = recall_score(y_test, preds, labels=[minority_idx], average="micro", zero_division=0)
        ranked = [BAND_RANK[c] for c in label_encoder.classes_]
        diff = np.abs(np.array([ranked[i] for i in y_test]) - np.array([ranked[i] for i in preds]))
        pct_within_one = 100.0 * (diff <= 1).mean()
        results.append({
            "model": name, "accuracy": round(acc, 4), "f1_macro": round(f1_macro, 4),
            "f1_weighted": round(f1_weighted, 4), "minority_300k_recall": round(minority_recall, 4),
            "pct_within_one_band": round(pct_within_one, 1),
        })
        fitted[name] = (pipe, preds)
        log.info(f"{name}: accuracy={acc:.4f}  f1_macro={f1_macro:.4f}  f1_weighted={f1_weighted:.4f}  "
                  f"300K+_recall={minority_recall:.4f}  within_1_band={pct_within_one:.1f}%")

    results_df = pd.DataFrame(results).sort_values("f1_macro", ascending=False)
    results_df.to_csv(REPORTS_DIR / "classification_model_comparison.csv", index=False)
    best_name = results_df.iloc[0]["model"]
    best_pipe, best_preds = fitted[best_name]
    log.info(f"Best model (by macro-F1, which weighs the minority 300K+ class equally): {best_name}")

    # Honest tradeoff callout: compare the selected (likely balanced) model
    # against its unweighted counterpart, if one exists in the results.
    unweighted_counterpart = best_name.replace("_balanced", "")
    if unweighted_counterpart != best_name and unweighted_counterpart in fitted:
        base_row = results_df[results_df.model == unweighted_counterpart].iloc[0]
        best_row = results_df[results_df.model == best_name].iloc[0]
        log.info(f"Tradeoff vs unweighted {unweighted_counterpart}: "
                  f"accuracy {base_row['accuracy']:.3f}->{best_row['accuracy']:.3f}, "
                  f"300K+ recall {base_row['minority_300k_recall']:.3f}->{best_row['minority_300k_recall']:.3f}, "
                  f"macro-F1 {base_row['f1_macro']:.3f}->{best_row['f1_macro']:.3f}")

    report = classification_report(y_test, best_preds, target_names=label_encoder.classes_, zero_division=0)
    log.info(f"Classification report ({best_name}):\n{report}")
    (REPORTS_DIR / "classification_report.txt").write_text(f"Best model: {best_name}\n\n{report}")

    cm = confusion_matrix(y_test, best_preds)
    cm_df = pd.DataFrame(cm, index=label_encoder.classes_, columns=label_encoder.classes_)
    cm_df.to_csv(REPORTS_DIR / "confusion_matrix.csv")
    log.info(f"Confusion matrix (rows=actual, cols=predicted):\n{cm_df}")

    # Adjacent-band error analysis: label_encoder sorts classes alphabetically,
    # NOT by salary order, so band order is re-derived explicitly via BAND_RANK.
    ranked_classes = [BAND_RANK[c] for c in label_encoder.classes_]
    actual_ranks = np.array([ranked_classes[i] for i in y_test])
    pred_ranks = np.array([ranked_classes[i] for i in best_preds])
    diff = np.abs(actual_ranks - pred_ranks)
    log.info(f"Prediction band-distance distribution (0=exact, 1=adjacent band, etc.):\n"
              f"{pd.Series(diff).value_counts().sort_index()}")
    pct_within_one_band = 100.0 * (diff <= 1).mean()
    log.info(f"Within +/-1 salary band: {pct_within_one_band:.1f}% of predictions "
              f"(vs {100*accuracy_score(y_test, best_preds):.1f}% exact match)")

    joblib.dump(best_pipe, MODELS_DIR / "salary_classification_pipeline.joblib")
    joblib.dump(label_encoder, MODELS_DIR / "salary_band_label_encoder.joblib")
    log.info(f"Saved model -> {MODELS_DIR / 'salary_classification_pipeline.joblib'}")

    log.info("=== ML LAYER: Salary Classification complete ===")
    return results_df


if __name__ == "__main__":
    main()
