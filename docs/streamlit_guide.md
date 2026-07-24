# Streamlit App Guide

The app lives in `streamlit_app/app.py` (the pages and logic) and
`streamlit_app/theme.py` (all the CSS and reusable UI pieces, kept
separate so styling never gets tangled up with the actual data logic).

Run it locally:

```bash
streamlit run streamlit_app/app.py
```

It needs the feature store and trained models to already exist on disk -
if you clone this fresh, run the ETL and ML scripts first (see
`docs/how_to_run.md`). If any required file is missing, the app shows a
setup screen with the exact commands to run instead of crashing with a
Python error.

## The 7 tabs

**1. Salary Predictor** - fill in a profile (role, country, experience,
remote status, and so on) and get back a predicted salary, a salary band,
and a percentile within that role family. The prediction comes from the
real trained regression and classification pipelines in `ml/models/`, not
a lookup table. It also suggests other roles that pay more for the same
profile, and shows the model's honest confidence level - this app never
claims more certainty than the model actually has.

**2. Market Dashboards** - filter the full feature store live by region,
role family, year, or a free-text job title search. Charts update
instantly: top roles by median salary, top countries, a year-over-year
trend line, and skill-tag salary premiums. Every chart and every filtered
table can be downloaded as CSV, Excel, or a PNG image.

**3. Career & Skills** - pick your current role, country, and experience
level, and get a ranked list of role families that pay more for the same
profile. You can bookmark any recommendation with the Save button - saved
roles stick around for the rest of your browser session and can be
exported. Below that is the full skill-tag premium table (which title
keywords are tied to higher or lower pay).

**4. Statistics** - every hypothesis test from
`src/analysis/statistics_report.py`, rendered with plain-language
explanations, significance badges, and effect sizes. See
`docs/statistics_guide.md` for the full written-out version of everything
shown here.

**5. Segments & Anomalies** - the KMeans personas from
`ml/04_employee_segmentation.py` and the Isolation Forest anomaly list from
`ml/05_anomaly_detection.py`, plus the real SHAP explainability plots from
`ml/06_model_explainability_shap.py`. This is the newest tab and the one
that shows off the unsupervised side of the ML layer.

**6. Model Insights** - the regression and classification model metrics,
pulled live from the actual training reports (not hand-typed numbers that
could drift out of date), with expandable "honest framing" sections
explaining what each metric really means and what was tried but not
shipped.

**7. About & Data Quality** - the full pipeline walkthrough, known
limitations stated directly instead of hidden, the tech stack, and overall
dataset stats.

## Design decisions worth knowing

**Why the app reads from JSON/CSV report files instead of hardcoding
numbers** - every metric shown (R², accuracy, cluster counts, p-values) is
read from a file the training scripts actually wrote. If you retrain a
model with different data, the app's numbers update automatically the next
time it reloads - nothing needs to be manually kept in sync.

**Why `@st.cache_data` / `@st.cache_resource`** - the feature store has
70,000+ rows and the models take a few seconds to load. Caching means that
work happens once per app session instead of on every single button click
or filter change.

**Why downloads write to memory, not disk** - `to_excel_bytes()` in
`app.py` builds the Excel file in an in-memory buffer instead of a temp
file, so nothing gets left behind on the server between users.

**Why bookmarks use `st.session_state` and not a database** - this is a
demo app, and bookmarks only need to last for one browsing session. Adding
a real database just for that would be more infrastructure than the
feature is worth here.

## Where the styling lives

All colors, fonts, card styles, and layout rules are design tokens at the
top of `theme.py` (`PRIMARY`, `SECONDARY`, `ACCENT`, and so on). Change a
color there and it updates everywhere in the app - buttons, badges,
charts, KPI cards - since every page pulls from the same constants instead
of hardcoding colors inline.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
