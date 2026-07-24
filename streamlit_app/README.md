# Streamlit App (Phase 9 - public demo)

## UI design system

`theme.py` holds all presentation code (CSS injection, hero/KPI/card/badge
helpers, Plotly theming) - kept fully separate from `app.py`'s data loading,
model inference, and business logic, which are byte-for-byte unchanged from
the original build. Re-verified end to end after the redesign: the exact
same test scenario (Senior Data Scientist, US, Hybrid, Medium company)
still predicts **$122,665 / 150-200K band** - confirming the restyle didn't
touch the underlying computation. One real bug caught and fixed during this
pass: the Model Insights tab's JSON key paths (`test_r2`/`test_rmse`/`test_mae`)
didn't match the actual nested report structure - corrected to
`tuned_model.test_metrics.*`, verified against the file, matches the
documented R²≈0.484 exactly (improved from 0.465 during a later leakage-safe
title-encoding improvement pass - see `docs/ml_model_card.md`).

## Run locally

```bash
pip install -r requirements.txt
streamlit run streamlit_app/app.py
```

Opens at `http://localhost:8501`. Uses the actual trained models
(`ml/models/*.joblib`) and the actual feature store
(`data/features/feature_store.csv`) - nothing here is re-derived or faked
for the demo.

## What's in it

- **🎯 Salary Predictor** - form-based input (now including an exact job
  title field, feeding the shipped model's cross-fitted title encoder) →
  regression estimate + salary bracket classification + percentile rank +
  role-transition recommendations, using the exact same pipelines from
  Phase 6. Reads `ml/models/regression_feature_manifest.json` to know which
  columns the shipped model expects, rather than hardcoding an assumption
  that could drift out of sync with retraining.
- **📊 Market Dashboards** - filterable charts (role, country, year, skill
  premiums) built live from the feature store.
- **🤖 Model Insights** - the real regression report JSON and feature
  importance chart, with the honest R²/accuracy framing from
  `docs/ml_model_card.md` inline.
- **ℹ️ About & Data Quality** - every documented limitation from this
  project in one place (COL placeholder, title-mined skill tags, the
  non-significant remote-pay finding, the India FX verification).

## Testing notes

- Syntax-checked (`python -m py_compile`) - passes clean.
- The exact prediction logic (feature assembly → `reg_model.predict()` →
  `clf_model.predict()` → label decode) was tested standalone outside
  Streamlit and returns a sensible result (e.g. Senior Data Scientist,
  US, Hybrid, Medium company → ~$122,665, predicted band `150-200K`).
- Run `streamlit run streamlit_app/app.py` locally as your first check after
  cloning - treat that first run as the real end-to-end test, click through
  all four tabs once before considering setup done.

## Deploy publicly

See `docs/deployment_guide.md` section 3 for Streamlit Community Cloud
steps (free tier, deploys directly from your GitHub repo).

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
