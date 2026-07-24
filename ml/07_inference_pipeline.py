"""
07_inference_pipeline.py
ML LAYER -- Deployment-Ready Inference

Every script before this one (01-06) is for TRAINING: it reads the whole
feature store, fits a model, and saves it to ml/models/. This file is
different on purpose -- it is for SERVING: given ONE new person's details,
it loads the already-trained models from disk and returns every prediction
this platform can make about them, in one call. This is the exact module
the Streamlit app imports (see streamlit_app/app.py) so the app never has
to know HOW a model works, only how to call it.

Kept in one class so a new consumer (a future API endpoint, a batch script,
a notebook) only needs one import instead of stitching together five
separate joblib.load() calls with five different preprocessing steps.

Run a quick manual check:
    python ml/07_inference_pipeline.py
"""

import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.etl.utils.logger import get_logger

log = get_logger("inference_pipeline")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "ml" / "models"


class SalaryIntelligenceInference:
    """One object, loaded once, that can answer every ML question this
    platform supports for a single new observation:
      - predict_salary(...)     regression
      - predict_band(...)       classification
      - assign_segment(...)     clustering / persona
      - check_anomaly(...)      isolation forest

    All four expect the SAME plain dict of raw inputs -- the class handles
    building the right feature row for each underlying model internally, so
    the caller (e.g. the Streamlit form) doesn't need to know the internal
    feature engineering details of any single model.
    """

    def __init__(self):
        self.regressor = joblib.load(MODELS_DIR / "salary_regressor_hgb.joblib")
        with open(MODELS_DIR / "regression_feature_manifest.json") as f:
            self.regression_manifest = json.load(f)

        self.classifier = joblib.load(MODELS_DIR / "salary_classification_pipeline.joblib")
        self.band_label_encoder = joblib.load(MODELS_DIR / "salary_band_label_encoder.joblib")

        seg_path = MODELS_DIR / "segmentation_pipeline.joblib"
        self.segmentation = joblib.load(seg_path) if seg_path.exists() else None

        anomaly_path = MODELS_DIR / "anomaly_detection_pipeline.joblib"
        self.anomaly = joblib.load(anomaly_path) if anomaly_path.exists() else None

        log.info("Inference pipeline loaded: regression + classification"
                 + (" + segmentation" if self.segmentation else "")
                 + (" + anomaly detection" if self.anomaly else ""))

    # ------------------------------------------------------------------
    # 1. SALARY PREDICTION (regression)
    # ------------------------------------------------------------------
    def predict_salary(self, raw_input: dict) -> dict:
        cols = (self.regression_manifest["numeric_cols"]
                + self.regression_manifest["categorical_cols"]
                + self.regression_manifest["high_card_cols"])
        row = pd.DataFrame([{c: raw_input.get(c) for c in cols}])
        predicted = float(self.regressor.predict(row)[0])
        return {
            "predicted_salary_usd": round(predicted, 0),
            "feature_set_used": self.regression_manifest["feature_set"],
        }

    # ------------------------------------------------------------------
    # 2. SALARY BAND (classification)
    # ------------------------------------------------------------------
    def predict_band(self, raw_input: dict) -> dict:
        # classifier was trained on the 'raw' feature set only (see
        # 02_salary_classification.py docstring) -- no job_title_raw
        prep = self.classifier.named_steps["prep"]
        expected_cols = []
        for _, _, cols in prep.transformers:
            expected_cols.extend(cols)
        row = pd.DataFrame([{c: raw_input.get(c) for c in expected_cols}])
        pred_encoded = self.classifier.predict(row)[0]
        probs = self.classifier.predict_proba(row)[0]
        band = self.band_label_encoder.inverse_transform([pred_encoded])[0]
        top_prob = float(np.max(probs))
        return {
            "predicted_salary_band": band,
            "confidence_pct": round(top_prob * 100, 1),
        }

    # ------------------------------------------------------------------
    # 3. SEGMENTATION (which persona this observation is closest to)
    # ------------------------------------------------------------------
    def assign_segment(self, raw_input: dict) -> dict:
        if self.segmentation is None:
            return {"error": "Segmentation model not trained yet -- run ml/04_employee_segmentation.py"}
        feats = self.segmentation["features"]
        row = pd.DataFrame([{c: raw_input.get(c) for c in feats}])
        row_imputed = pd.DataFrame(self.segmentation["imputer"].transform(row), columns=feats)
        row_scaled = self.segmentation["scaler"].transform(row_imputed)
        cluster_id = int(self.segmentation["kmeans"].predict(row_scaled)[0])
        distance_to_center = float(
            np.linalg.norm(row_scaled - self.segmentation["kmeans"].cluster_centers_[cluster_id])
        )
        return {"cluster_id": cluster_id, "distance_to_cluster_center": round(distance_to_center, 2)}

    # ------------------------------------------------------------------
    # 4. ANOMALY CHECK (does this look like a suspicious / unusual combo?)
    # ------------------------------------------------------------------
    def check_anomaly(self, raw_input: dict) -> dict:
        if self.anomaly is None:
            return {"error": "Anomaly model not trained yet -- run ml/05_anomaly_detection.py"}
        feats = self.anomaly["features"]
        row = pd.DataFrame([{c: raw_input.get(c) for c in feats}])
        row_imputed = pd.DataFrame(self.anomaly["imputer"].transform(row), columns=feats)
        row_scaled = self.anomaly["scaler"].transform(row_imputed)
        flag = int(self.anomaly["iso_forest"].predict(row_scaled)[0])
        score = float(self.anomaly["iso_forest"].decision_function(row_scaled)[0])
        return {
            "is_anomaly": flag == -1,
            "anomaly_score": round(score, 3),
            "plain_language": (
                "This combination of features looks unusual compared to the rest of the market."
                if flag == -1 else
                "This combination of features looks typical for the market."
            ),
        }

    # ------------------------------------------------------------------
    # One call that runs all four and returns a single combined answer --
    # this is the method the Streamlit "Salary Forecasting" page calls.
    # ------------------------------------------------------------------
    def full_report(self, raw_input: dict) -> dict:
        return {
            "salary_prediction": self.predict_salary(raw_input),
            "salary_band": self.predict_band(raw_input),
            "segment": self.assign_segment(raw_input),
            "anomaly_check": self.check_anomaly(raw_input),
        }


def _example_input() -> dict:
    """A realistic example row, used only for the manual smoke-test below."""
    return {
        "role_family": "Data Scientist", "region": "North America",
        "experience_level": "Mid-level", "remote_status": "Remote",
        "company_size": "Medium", "employment_type": "Full-time",
        "measurement_type": "self_reported_actual", "job_title_raw": "Data Scientist",
        "seniority_rank": 2, "remote_index": 1.0, "company_scale_score": 2.0,
        "work_year": 2025, "col_index": 100.0, "skill_tag_count": 2,
        "has_ml": 1, "has_ai": 0, "has_cloud": 1, "has_bigdata": 0, "has_bi": 0,
        "has_nlp_cv": 0, "has_leadership": 0, "has_architecture": 0,
        "has_analytics": 1, "has_engineering": 0,
        "salary_usd": 130000,  # only used by segmentation/anomaly features
    }


if __name__ == "__main__":
    log.info("=== Inference pipeline smoke test ===")
    engine = SalaryIntelligenceInference()
    example = _example_input()
    result = engine.full_report(example)
    log.info(f"Example input: {example}")
    log.info(f"Full report:\n{json.dumps(result, indent=2, default=str)}")
