# ML Model Card - Phase 6 (updated after I went back and tried to improve it)

> I went back after the first build and tried two specific improvements.
> Both were actually measured, not just guessed at - one worked and got
> shipped, one didn't and got left out. The original models are still in
> git history / `docs/business_case_study.md` if you want to compare.

## 1. Salary Prediction (Regression)

**Script**: `ml/01_train_salary_regression.py` (shared preprocessing lives in `ml/ml_utils.py`)
**Target**: `salary_usd` | **Test set**: 20% holdout, 3-fold CV | outliers excluded throughout

I trained and compared three different feature sets on purpose, so leakage
risk is something I actually measured instead of just assumed:

| Feature set | Best model | Test R² | RMSE | MAPE | Leakage risk |
|---|---|---|---|---|---|
| `raw` | HistGradientBoosting | 0.465 | $54,249 | 39.6% | None - safe for new data |
| `engineered` | HistGradientBoosting | 0.466 | $54,160 | 39.3% | Real but small (+0.002 R² over raw) - uses full-dataset target averages |
| **`raw_plus_title`** ⭐ shipped | HistGradientBoosting | **0.484** | **$53,255** | **38.4%** | None - `job_title_raw` gets encoded with scikit-learn's cross-fitted `TargetEncoder(cv=5)` |

**The improvement that actually worked**: adding `job_title_raw` (I'd left
it out entirely at first - 4,306 distinct values is too many for one-hot
encoding) through a proper cross-fitted target encoder added a real
**+0.019 R²** over the title-free `raw` set. That's a genuine gain, not
just rounding noise. `TargetEncoder(cv=5)` encodes each training fold using
only the *other* folds' target values, which is the standard leakage-safe
way to target-encode a high-cardinality column - this is a different kind
of risk than `engineered`'s full-dataset averages, and I explain that
distinction directly in the code comments in `ml_utils.py`.

**Why I didn't ship `engineered` even though its R² was similar**: its
features (`skill_premium_score`, `career_growth_score`, `demand_score`,
`market_competitiveness_index`, `market_opportunity_index`) are computed as
group averages of the target over the *whole* dataset, not cross-fitted.
That's a real, if small, leakage risk - it could inflate the reported
score without actually holding up on truly new data, since those features
can't be computed in advance for something that hasn't happened yet.
`raw_plus_title` gives a **bigger** improvement with **less** leakage risk,
so it was the clear choice.

**Hyperparameter tuning** on the shipped `raw_plus_title` set: the best
params came out to `max_iter=300, max_depth=8, learning_rate=0.05,
l2_regularization=0.0`, giving test R²=0.484, RMSE=$53,240, MAPE=38.4% -
basically the same as the untuned result, which tells me the gain really
came from the title encoding, not from hyperparameter search.

**How this compares to just guessing, for honest scale**: predicting the
dataset average for every single row gives MAE=$59,057; the shipped
model's MAE is $41,418 - about a 30% error reduction, which is real, but
it's still a wide range compared to the ~$130K median salary. There's a
real ceiling here I can't get past with this data: no actual skills
taxonomy, no continuous years-of-experience number, no company identity, no
negotiation history. Title-level detail was the biggest lever available in
this dataset, and it's now being used.

## 2. Salary Classification (band prediction) - an experiment that honestly didn't win

**Script**: `ml/02_salary_classification.py` - uses the same `raw` feature
set (no title encoding here - mixing a feature that was fit for predicting
`salary_usd` into a model predicting a different target, `salary_band`,
would need its own separate leakage check, which I left out of scope for
now).

I ran a real experiment: trained a **class-balanced** version
(`class_weight="balanced"`) of every model and compared it against the
unweighted version, using **macro-F1** as the tiebreaker (which treats the
rare `300K+` class equally instead of letting the common classes dominate
the score).

| Model | Accuracy | Macro-F1 | 300K+ Recall | Within ±1 band |
|---|---|---|---|---|
| **HistGradientBoosting (unweighted)** ⭐ shipped | **38.8%** | **0.313** | 0.3% | 75.0% |
| HistGradientBoosting (balanced) | 28.9% | 0.305 | 59.5% | 63.1% |
| LogisticRegression (unweighted) | 39.0% | 0.312 | 0.0% | 74.9% |
| LogisticRegression (balanced) | 29.0% | 0.306 | 61.6% | 64.0% |
| RandomForest (unweighted) | 38.5% | 0.312 | 0.3% | 75.2% |
| RandomForest (balanced) | 28.5% | 0.304 | 59.7% | 63.4% |

**The honest result**: balancing massively improves how often the model
catches the rare `300K+` class (0.3% → about 60% recall), but it actually
*lowers* macro-F1 overall (0.313 → 0.305) - the losses across the five
common classes outweigh the gain on this one rare class. **I kept the
unweighted model shipped** because it wins on the metric I actually chose
to optimize for. I'm reporting this as a real negative result instead of
hiding it - if your priority is specifically "never completely miss a
$300K+ earner" rather than balanced overall performance, the balanced
version is the better pick, and both versions are saved in
`ml/reports/classification_model_comparison.csv` so that tradeoff is there
if anyone needs it.

**The number that actually matters here, unchanged**: 38.8% exact-band
accuracy sounds low, but **75.0% of predictions land within one adjacent
band**. For a "which salary bracket am I probably in" feature, that's the
more useful number.

## 3. Role & Skill Recommendation Engine

I didn't change this from the original build - it's still a transparent,
content-based engine, not collaborative filtering, since there's no user
interaction history in this dataset to build one from. The original
reasoning is in `docs/business_case_study.md` and
`ml/03_role_and_skill_recommendation.py`.

## What changed in this improvement pass, summarized

| Attempt | Result | Shipped? |
|---|---|---|
| Cross-fitted target encoding of `job_title_raw` (regression) | **+0.019 R²**, real and leakage-safe | ✅ Yes |
| Class-balanced weighting (classification) | Improved minority recall, but *lowered* macro-F1 | ❌ No - kept unweighted, tradeoff written up |

I measured both attempts with the same amount of rigor - one worked, one
didn't, and I'm reporting both. That's the point of doing it this way: it's
the difference between tweaking things until a number looks good, and
actually running a controlled comparison and reporting what really
happened either way.

## 4. Employee Segmentation (clustering)

**Script**: `ml/04_employee_segmentation.py` - unsupervised, no target
label used. Groups every observation into a small number of "personas"
using KMeans on 6 numeric features (salary, seniority, remote index,
company scale, skill-tag count, cost-of-living index).

I didn't just pick a cluster count and move on - I tried k = 3 through 7
and kept whichever one scored best on silhouette score (a measure of how
tight and well-separated the clusters actually are), so the final choice
of k is a measured decision, not a guess:

| k | Silhouette score |
|---|---|
| 3 | 0.342 |
| **4** ⭐ selected | **0.366** |
| 5 | 0.319 |
| 6 | 0.340 |
| 7 | 0.324 |

The 4 personas it found are clearly different in a business sense - one
cluster is almost entirely India-based, lower cost-of-living-index rows
with a much lower average salary, which lines up exactly with what the SQL
geographic-intelligence queries already show. That's a good sign: two
completely different techniques (SQL grouping and unsupervised ML) agreeing
with each other is a form of validation neither one gets on its own.

**Why KMeans and not DBSCAN/hierarchical/GMM**: KMeans is fast enough to
run on 70,000+ rows, and its cluster centers translate directly into plain
persona descriptions ("High-Pay Senior Remote-First"), which matters more
for a business audience than squeezing out a marginally better score with a
fancier algorithm. Written up in the script's own docstring too, since it's
a deliberate tradeoff worth being able to explain out loud.

**Outputs**: `ml/reports/segmentation_cluster_profiles.csv` (one row per
persona with its averages), `ml/reports/segmentation_pca_scatter.png` (2D
visual), `ml/models/segmentation_pipeline.joblib` (so a brand-new
observation can be assigned a segment without retraining).

## 5. Anomaly Detection

**Script**: `ml/05_anomaly_detection.py` - Isolation Forest, `contamination=0.01`
(same 1% rate the ETL layer already uses for its own simple percentile
outlier flag, kept the same on purpose so the two are comparable).

The interesting part isn't the anomaly count on its own, it's comparing it
against the ETL's existing `is_salary_outlier` flag:

| | Count |
|---|---|
| Flagged by **both** methods (highest-confidence data-quality candidates) | 33 |
| Flagged by **ML only** (unusual multi-feature combination, e.g. a senior salary that's too high for an entry-level title) | 682 |
| Flagged by **ETL percentile only** (an extreme dollar figure, but otherwise a normal-looking row - e.g. a a senior, big-company salary) | 1,406 |

That split is the actual business value here: a plain percentile check on
`salary_usd` alone would either miss the 682 "looks normal in isolation but
wrong together" rows, or it would over-flag the 1,406 rows that are just
high earners, not mistakes. Isolation Forest tells them apart.

**Outputs**: `ml/reports/anomaly_detection_top_rows.csv` (the 50 most
anomalous rows, ready for a human reviewer), `ml/reports/anomaly_detection_report.json`,
`ml/models/anomaly_detection_pipeline.joblib`.

## 6. Explainability with real SHAP

**Script**: `ml/06_model_explainability_shap.py` - now that `pip install
shap` works in this environment, this sits ALONGSIDE (not instead of) the
permutation importance already in `01_train_salary_regression.py`, because
they answer different questions:

- **Permutation importance** - "how much does shuffling this feature hurt
  the model overall?" (global, cheap, model-agnostic)
- **SHAP values** - "for this ONE prediction, how many dollars did each
  feature push it up or down?" (both global and per-row, exact for tree
  models via `shap.TreeExplainer`)

Top global drivers by mean absolute SHAP value (i.e., dollars of typical
impact on a single prediction): the target-encoded `job_title_raw`,
`seniority_rank`, the cost-of-living `col_index`, and being in the `North
America` region - which lines up with what the SQL premium-analysis
queries and the permutation importance plot already showed. Three
independent methods agreeing is a stronger signal than any one of them
alone.

The script also writes one fully worked example
(`ml/reports/shap_example_explanation.json`) that explains a single
prediction dollar-by-dollar, starting from the model's average baseline -
this is exactly the "why did I get this number" explanation a real product
would show a user, and permutation importance alone cannot produce it.

## 7. Deployment-Ready Inference Pipeline

**Script**: `ml/07_inference_pipeline.py` - everything above this line is
about TRAINING (reads the full feature store, fits a model, saves it).
This one is about SERVING: given one new person's details, it loads the
already-trained models from disk and returns every prediction the platform
can make about them - salary estimate, salary band, persona/segment, and
an anomaly check - from a single `SalaryIntelligenceInference` object.

This is the exact class `streamlit_app/app.py`'s Salary Forecasting page
imports, so the app never re-implements any model-loading or preprocessing
logic - it just calls `engine.full_report(user_inputs)` and renders
whatever comes back.

## What changed in this improvement pass, summarized

| Attempt | Result | Shipped? |
|---|---|---|
| Cross-fitted target encoding of `job_title_raw` (regression) | **+0.019 R²**, real and leakage-safe | ✅ Yes |
| Class-balanced weighting (classification) | Improved minority recall, but *lowered* macro-F1 | ❌ No - kept unweighted, tradeoff written up |
| KMeans employee segmentation | 4 personas, validated against SQL's own geographic breakdown | ✅ Yes |
| Isolation Forest anomaly detection | Found 682 rows a plain percentile check would miss entirely | ✅ Yes |
| Real SHAP (vs. permutation importance only) | Confirms the same top drivers 3 independent methods agree on | ✅ Yes, added alongside the original |

I measured every attempt with the same amount of rigor - most worked, one
didn't, and I'm reporting all of them. That's the point of doing it this
way: it's the difference between tweaking things until a number looks
good, and actually running a controlled comparison and reporting what
really happened either way.

## What I deliberately didn't build

- **A demand forecasting model** - Phase 3's SQL already has a
  recursive-CTE 3-year forecast (Q69), and file 11 of the SQL layer added a
  second one (Q119). A proper time-series model would need more than the 6
  years of yearly data I have to meaningfully beat those simple baselines.
- **XGBoost / LightGBM / CatBoost** - `ml_utils.py`'s `MODELS` dict is a
  plain Python dict specifically so adding these later is a one-line
  change; sklearn's `HistGradientBoosting` is already the same algorithm
  family (histogram-based boosting), so the expected gain is small.
- **Ordinal-aware classification** - most of the classification errors are
  already "off by one adjacent band," which is a natural ordinal
  structure. A model that explicitly uses that ordering instead of
  treating the bands as unrelated categories is a reasonable next thing to
  try - I just haven't gotten to it yet.

## Reproducing these results

```bash
python ml/01_train_salary_regression.py
python ml/02_salary_classification.py
python ml/03_role_and_skill_recommendation.py "Data Scientist" "IN" "Senior"
python ml/04_employee_segmentation.py
python ml/05_anomaly_detection.py
python ml/06_model_explainability_shap.py   # needs: pip install shap
python ml/07_inference_pipeline.py          # quick manual smoke test
```
Models get saved to `ml/models/` (`salary_regressor_hgb.joblib` now expects
`job_title_raw` as an extra input - see `regression_feature_manifest.json`
for the exact list of columns it ships with; `streamlit_app/app.py` reads
that manifest directly instead of hardcoding the column list).

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
