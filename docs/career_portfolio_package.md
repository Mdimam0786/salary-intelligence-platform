# Career & Portfolio Package - Salary Intelligence Platform

Everything I need to name it, describe it, ship it to GitHub, put it on my
resume, my portfolio site, LinkedIn, and prep for an interview on it - all
in one file so I'm not hunting across a dozen docs. Every number in here
comes straight from the actual project (71,531 raw records / 70,092 after
outlier removal, 94 countries, 12 role families, 2020-2025, 125 SQL
queries, 6 ML modules, 17-page Power BI report, 7-tab Streamlit app, 7
notebooks, 100 documented business insights). Nothing here is invented or
rounded up to sound better than it is.

---

# PART 1 - Project Name

## Best GitHub repository name
**`salary-intelligence-platform`**

Why: lowercase-with-hyphens is the GitHub convention, it's short enough to
type from memory, and it says exactly what the repo does without needing a
tagline. "Platform" signals scope (multiple layers - SQL, ML, BI, app) not
just "a script."

## Best professional project title
**Salary Intelligence Platform - End-to-End Data Engineering, Analytics & ML Pipeline**

Why: leads with the product name, then states the disciplines covered in
order of how a hiring manager scans a title - engineering first (can this
person build pipelines), analytics second (can they find insights), ML
third (can they model). Matches how the project actually flows.

## Best resume project title
**Salary Intelligence Platform | PostgreSQL, SQL, Python, ML, Power BI, Streamlit**

Why: resume titles get scanned in under 2 seconds and often parsed by an
ATS - putting the tech stack directly in the title (not just the body)
means it's picked up even if the ATS only indexes titles and headers.

## Best LinkedIn project title
**Salary Intelligence Platform - 71K+ Salary Records, PostgreSQL Warehouse, 6 ML Models, 17-Page Power BI Dashboard**

Why: LinkedIn's Featured/Projects section rewards a title that front-loads
a concrete number - "71K+ records" and "6 ML models" are the two most
scannable, credibility-building facts, and they're both true, measured
numbers, not inflated ones.

## Best portfolio site title
**Salary Intelligence Platform**
*(subtitle: "From two raw CSVs to a live salary-prediction app - PostgreSQL, 125 SQL queries, 6 ML models, Power BI, and Streamlit.")*

Why: a portfolio site has room to breathe, so the title stays clean and
the subtitle carries the technical weight - visitors read the title first,
then decide whether to read further based on the subtitle's specificity.

## Alternative names, ranked best to worst

1. **`salary-intelligence-platform`** - clear, matches what's actually
   built, no gimmicks. (current name, keep it)
2. `data-salary-analytics-platform` - accurate but generic; doesn't
   distinguish from hundreds of similarly-named repos.
3. `global-salary-insights` - reads more like a dashboard-only project;
   undersells the ML and warehouse layers.
4. `salary-predictor-ml` - actively misleading, since prediction is one of
   six ML modules, not the whole project.
5. `techsalary-analytics` - ties the project to "tech" specifically, but
   12 role families here go beyond narrowly-defined tech roles.
6. `salarydw` / `salary-dw` - too cryptic for a portfolio piece; fine as an
   internal database name (which it already is - `salary_dw`), bad as a
   repo name a recruiter has to parse cold.

---

# PART 2 - GitHub Description

**Short (about 150 characters):**
> End-to-end salary analytics platform: PostgreSQL warehouse, 125 SQL queries, 6 ML models (incl. SHAP), 17-page Power BI dashboard, and a live Streamlit app.

**Medium:**
> A full analytics build covering 71,531 real salary records across 94 countries. Raw CSVs → PostgreSQL star schema → 125 SQL queries → statistical testing → 6 ML modules (regression, classification, recommendation, segmentation, anomaly detection, SHAP) → a 17-page Power BI report → a live Streamlit app.

**Long:**
> This project turns two raw salary datasets into a complete analytics platform, the way a real company would build one. It starts with data cleaning and reconciliation (the two source files turned out to share overlapping lineage, so they're kept separate rather than double-counted), moves into a proper PostgreSQL star schema (1 fact table, 9 dimensions), and layers on 125 analytical SQL queries covering window functions, recursive CTEs, and hand-built pivots. On top of that sits a full statistical testing suite (ANOVA, chi-square, Welch's t-test, confidence intervals), six machine learning modules (salary regression, salary-band classification, a content-based role/skill recommender, KMeans employee segmentation, Isolation Forest anomaly detection, and real SHAP explainability), a 17-page Power BI dashboard driven by 6 DAX files, and a 7-tab Streamlit app that serves live predictions from the actual trained models. Every proxy metric and every negative experiment result is documented honestly rather than hidden - see `docs/ml_model_card.md` and `docs/business_insights.md`.

**One-sentence version:**
> An end-to-end salary analytics platform - PostgreSQL warehouse, 125 SQL queries, 6 ML models, a 17-page Power BI dashboard, and a live Streamlit app - built on 71,531 real salary records across 94 countries.

**Recruiter version:**
> Full-stack data project demonstrating SQL (125 queries), Python ETL, statistical testing, machine learning (regression/classification/clustering/anomaly detection/SHAP), Power BI (DAX + 17 pages), and app deployment (Streamlit) - built on real, cleaned salary data, with every model metric and limitation reported honestly.

**Open-source version:**
> MIT-licensed salary analytics platform. Clone it, point it at your own PostgreSQL instance, and you get a working data warehouse, 125 ready-to-run SQL queries, 6 trained ML models, a Power BI build spec, and a Streamlit app - plus 20 documentation files and 7 fully-executed notebooks explaining every design decision along the way.

---

# PART 3 - GitHub Topics

Ranked by relevance (most important/searched-for first):

1. `machine-learning`
2. `data-engineering`
3. `postgresql`
4. `python`
5. `sql`
6. `data-analysis`
7. `data-science`
8. `power-bi`
9. `streamlit`
10. `etl`
11. `scikit-learn`
12. `shap`
13. `data-visualization`
14. `star-schema`
15. `statistics`
16. `dashboard`
17. `anomaly-detection`
18. `clustering`
19. `regression`
20. `classification`
21. `dax`
22. `business-intelligence`
23. `hypothesis-testing`
24. `feature-engineering`
25. `jupyter-notebook`
26. `portfolio-project`
27. `salary-prediction`
28. `analytics-engineering`

GitHub allows up to 20 topics per repo - if trimming, keep 1-20 from the
list above and drop the rest; that ordering already puts the highest-value
search terms first.

---

# PART 4 - GitHub Repository Structure

## Ideal folder structure
The current structure already matches best practice for a project this
size - see `docs/folder_structure.md` for the full annotated tree. Summary:
`data/` (raw → staging → warehouse → features, each stage kept separate
and never overwritten), `src/` (ETL + analysis code), `sql/` (DDL +
queries), `ml/` (training scripts + models + reports), `powerbi/`,
`streamlit_app/`, `notebooks/`, `docs/`. No changes needed here.

## What should remain
Everything currently in the repo - every layer is real, runs, and is
documented. Nothing is a placeholder pretending to be a finished feature.

## What should be removed before pushing to GitHub
- `logs/*.log` - these are personal runtime logs from development sessions
  (timestamps, local file paths). Safe to delete before the first commit;
  they regenerate automatically the next time any script runs, and
  `logs/` should be gitignored going forward (see below) so they don't
  clutter every subsequent commit's diff.
- `__pycache__/` directories, if any exist locally - never commit these.
- Anything a future `.env` file would contain (there's no real `.env` in
  this repo, only `.env.example`, which is correct - keep it that way).

## What should be .gitignored
```
# Environments
.venv/
venv/
__pycache__/
*.pyc
.env

# Logs (regenerate on every run - see docs/how_to_run.md)
logs/*.log

# OS/editor noise
.DS_Store
.vscode/settings.json
*.swp

# Large model artifacts - keep them tracked normally UNLESS the repo
# grows past GitHub's soft size warnings; if so, consider Git LFS instead
# of gitignoring ml/models/*.joblib outright, since a recruiter cloning
# the repo should be able to run the Streamlit app immediately without
# retraining everything first.
```

## Suggested release version
**v1.0.0** - this is a complete, working system across every layer (data,
SQL, stats, ML, BI, app), not a partial/in-progress build, so it earns a
full 1.0 rather than a 0.x pre-release tag.

## Suggested repository visibility
**Public.** The dataset is built from public sources (documented in
`docs/data_dictionary.md`), there's no proprietary or sensitive
information anywhere in the repo, and the entire point of a portfolio
project is that people can see it.

## Suggested license
**MIT** (already in place, see `LICENSE`) - the most recognizable
permissive license to a recruiter or hiring manager, and it correctly
signals "use this however you want, just keep the attribution."

## Suggested badges / shields
Already implemented in `README.md`: Python, PostgreSQL, License, Power
BI, Streamlit, scikit-learn, SHAP. That's the right set - enough to
signal the stack at a glance without turning the README header into
wall-to-wall badges (which starts to look like padding past about 7-8).

Optional additions once the app is actually deployed:
- A "Streamlit App" badge with a live link (`https://img.shields.io/badge/Streamlit-Live%20App-FF4B4B`) linking directly to the deployed URL
- A GitHub Actions badge, only if a CI workflow gets added later (not
  currently part of this project, and not worth adding purely for the
  badge)

## Suggested repository homepage
Once deployed, set the GitHub repo's "Website" field (top-right of the
repo page, next to the description) to the live Streamlit Cloud URL. This
is a one-click way for a recruiter to reach the live demo without reading
the README first.

## Suggested social preview image
GitHub lets you set a custom 1280x640px image (Settings → General →
Social preview). A good one here: a clean screenshot of the Streamlit
app's Salary Predictor tab, or the Power BI Executive Overview page - pick
whichever renders more legibly at thumbnail size when the repo link gets
shared on LinkedIn/Twitter. Avoid a wall of text or a dense chart; a
recruiter scrolling past needs to recognize "this is a working app" in
under a second.

---

# PART 5 - README Review

## Score: 87 / 100

Breaking that down:

| Category | Score | Why |
|---|---|---|
| Structure & scannability | 18/20 | Clear sections, TOC-style anchor links, good use of tables and a code-block architecture diagram |
| Technical credibility | 20/20 | Real numbers throughout (R²=0.484, 125 queries, p=0.146), no vague claims |
| Honesty / self-awareness | 20/20 | Actively reports a negative result (remote pay not significant) and a proxy-metric caveat instead of hiding them - rare and valuable |
| Visual proof | 12/20 | Has a 3-image table, but the Streamlit link, `.pbix` download, and demo video are still placeholders - this is the single biggest thing pulling the score down |
| Setup/run instructions | 9/10 | Clear, copy-pasteable, correctly ordered, points to a deeper guide for troubleshooting |
| Author/contact section | 8/10 | Present and complete, could add a one-line "open to opportunities" note if actively job-searching |

## What's excellent
- The "Why this isn't just another notebook" section - it's specific
  (names the actual bugs found, actual experiments run) instead of
  generic "I did data cleaning and EDA."
- Leading with real, sometimes unflattering findings (remote pay isn't
  significant, R² is only 0.48) instead of only highlighting wins. This
  is the single strongest signal of technical maturity in the whole
  README - most portfolio READMEs only show green checkmarks.
- The architecture diagram as plain-text ASCII in a code block - renders
  identically everywhere (GitHub, a PDF export, a terminal `cat`), unlike
  an image that can break or go stale.

## What's missing
- **Real screenshots/GIFs of the actual running app** - right now the
  image table shows analysis charts, which is good, but a recruiter also
  wants to see the *product* (the Streamlit UI itself, a Power BI page)
  before clicking through.
- The live demo links are placeholders. Until they're filled in, the
  "Live Demo" section - which is the very first thing a reader sees - is
  the weakest part of the README, not the strongest.

## What recruiters love
Concrete numbers in the first paragraph (71,531 records, 94 countries),
the "what I found" bullets (they can be skimmed in 10 seconds and still
convey real technical depth), and the honest limitations section - it
reads as senior-level judgment, not junior over-claiming.

## What recruiters ignore
Long prose paragraphs beyond the first 2-3 sentences of any section - most
recruiters spend under 30 seconds on a README before deciding whether to
open the code. The current README is already good about staying bullet-
and-table-heavy; keep it that way as more sections get added.

## What should be first
Live Demo link, then the one-paragraph pitch, then the "what this project
produced" image table - this is already the current order and it's
correct. Don't move detailed architecture or setup instructions above the
demo link.

## What should be removed
Nothing structurally - the README is lean already. If anything, resist the
urge to add more prose sections later; add more images/tables instead.

## Screenshots required
1. Streamlit Salary Predictor tab, with a filled-in prediction result
   visible
2. Streamlit Market Dashboards tab, with a chart and the download buttons
   visible
3. Power BI Executive Overview page
4. Power BI ML Explainability page (shows off the SHAP work specifically)

## GIFs required
One short (10-15 second) GIF of the Salary Predictor tab: fill in the
form, click predict, result appears. This single GIF does more for
recruiter engagement than any other single addition - it proves the app
actually works without requiring a click-through.

## Architecture diagrams required
Already present (the ASCII pipeline diagram) - sufficient. A more polished
visual version (drawn in a tool like Excalidraw or draw.io) is a nice
upgrade for the portfolio site specifically, but not required in the
README itself.

## Workflow diagrams required
Not required beyond the existing architecture diagram - a second, more
granular "how the ETL steps flow" diagram would be redundant with what's
already in `docs/architecture_diagram.md` and `docs/data_flow_diagram.md`.

## What the feature list should look like
Already good (the "What's in here" table format) - keep numbers attached
to every claim (71,531 records, 125 queries, 6 ML modules), never a bare
adjective like "comprehensive" or "robust" without a number backing it.

## Should notebooks be mentioned?
Yes, and they already are, in three places (image table caption, project
structure tree, docs list) - this is correct. Notebooks signal "I can
communicate my process," which is a different (and recruiter-valued)
skill from just shipping working code.

## How Power BI should be mentioned
Current approach is right: a live download link placeholder plus a link
to the full page-by-page build guide, rather than trying to embed
screenshots of every one of the 17 pages in the README itself (that
belongs in the portfolio site or a dedicated docs page).

## How SQL should be mentioned
Current approach (a number - "125 SQL queries" - plus a link to the full
guide) is right. Avoid pasting raw SQL into the README itself; it's a
wall of text that pushes everything else below the fold.

## How ML should be mentioned
Current approach is strong: real metrics (R²=0.484, 75% within-one-band),
not just a list of algorithm names. Keep leading with the metric, not the
algorithm name - "R²=0.484" is what a hiring manager actually evaluates;
"HistGradientBoostingRegressor" is a footnote by comparison.

## How deployment should be mentioned
Correct to have both a "Live Demo" section at the top (for a reader who
just wants the link) and a "Running it yourself" section further down
(for a reader who wants to verify it themselves). Once actually deployed,
replace every placeholder link with the real one - this is the single
highest-priority remaining action item on the whole README.

## How the author section should look
Current version is right: name, GitHub, LinkedIn, email, and one line
inviting questions about the technical decisions. Resist adding a long
bio here - the README already established competence throughout; the
author section just needs to be findable and complete.

## How acknowledgements should look
Not currently present, and genuinely optional here - the two datasets are
already credited in the "Data sources" table, which functions as the
acknowledgement. A separate "Acknowledgements" section would be
redundant unless a specific person, mentor, or course materially shaped
the project.

## How future work should look
Current section is good: specific, technically grounded next steps (ISO
region mapping, ARIMA/Prophet forecasting, ordinal-aware classification),
not vague aspirations like "add more features." Keep every future-work
bullet tied to a real, currently-known limitation.

---

# PART 6 - Multiple Commits

This project was actually built across many development phases, then
uploaded to GitHub in one push. Below is an IDEAL development history -
how the commits would look if pushed incrementally as the work happened.
**These are not real commits and do not have real timestamps** - this is
a reference list for understanding and communicating the natural build
order, not a script for fabricating git history.

### Phase 1 - Project initialization
1. `Initial commit: project scaffold and README`
2. `Add .gitignore, .env.example, and LICENSE`
3. `Add requirements.txt with core dependencies`

### Phase 2 - Environment setup
4. `Set up Python virtual environment and folder structure`
5. `Add logger utility (src/etl/utils/logger.py)`
6. `Add project-wide path constants and config`

### Phase 3 - Dataset acquisition
7. `Add raw dataset: fact_salary_unified.csv`
8. `Add raw dataset: salaries_clean.csv`
9. `Document dataset sources and licensing in data_dictionary.md`

### Phase 4 - Data profiling
10. `Add 01_ingest_raw.py: raw data profiling script`
11. `Profile both raw sources, log column types and null rates`
12. `Discover overlapping lineage between the two raw sources`

### Phase 5 - Data cleaning
13. `Add 02_clean_and_reconcile.py: cleaning and dedup logic`
14. `Handle missing work_year and experience_level`
15. `Add outlier flagging via 1st/99th percentile rule`
16. `Rescue mis-bucketed "Other" role titles with keyword classifier`
17. `Add data validation checks (src/etl/utils/validation.py)`

### Phase 6 - Feature engineering
18. `Add 05_feature_engineering.py: build the ML feature store`
19. `Add cost-of-living reference table (illustrative placeholder)`
20. `Add title-keyword skill tag mining`
21. `Add composite scores: demand, career growth, market opportunity`
22. `Add sample-size reliability flag to skill tag premiums`

### Phase 7 - EDA
23. `Add exploratory data analysis notebook`
24. `Add statistics_report.py: ANOVA, chi-square, Welch's t-test`
25. `Add confidence intervals and correlation analysis`
26. `Add outlier analysis: IQR rule vs. ETL percentile flag comparison`

### Phase 8 - Visualization
27. `Add salary distribution and box plot charts`
28. `Add remote-premium-by-role chart`
29. `Add year-over-year trend visualization`

### Phase 9 - SQL development
30. `Add star schema DDL: dimensions and fact table`
31. `Add indexes, views, and materialized views`
32. `Add functions, stored procedure, and audit trigger`
33. `Add SQL queries 01-04: distribution, ranking, trends, premiums`
34. `Add SQL queries 05-08: geography, remote work, career, KPIs`
35. `Add SQL queries 09-11: salary bands, company intelligence, benchmarking`

### Phase 10 - Database integration
36. `Add 04_load_warehouse_postgres.py: automated DDL + COPY loader`
37. `Verify warehouse load: row counts match source`

### Phase 11 - Machine learning
38. `Add 01_train_salary_regression.py: HistGradientBoosting model`
39. `Add cross-fitted target encoding for job title (leakage-safe)`
40. `Add 02_salary_classification.py: salary band classifier`
41. `Add 03_role_and_skill_recommendation.py: content-based recommender`
42. `Add 04_employee_segmentation.py: KMeans clustering`
43. `Add 05_anomaly_detection.py: Isolation Forest`

### Phase 12 - Hyperparameter tuning
44. `Tune regression model: compare raw vs. raw+title feature sets`
45. `Experiment with class-balanced weighting for classifier`

### Phase 13 - Evaluation
46. `Add model comparison report and confusion matrix`
47. `Add permutation importance analysis`
48. `Cross-check Isolation Forest against ETL outlier flag`

### Phase 14 - Model explainability
49. `Add 06_model_explainability_shap.py: real SHAP values`
50. `Add worked per-row SHAP explanation example`

### Phase 15 - Notebook creation
51. `Build notebooks 00-05: full pipeline walkthrough`
52. `Build notebook 06: segmentation, anomaly, explainability`

### Phase 16 - Documentation improvements
53. `Add architecture, data flow, and star schema docs`
54. `Add SQL, statistics, and Streamlit guides`
55. `Add business_insights.md: 100 findings across 13 categories`
56. `Add interview_questions.md and FAQ`

### Phase 17 - UI enhancements
57. `Add Streamlit app: predictor, dashboards, model insights`
58. `Add Career & Skills, Statistics, and Segments & Anomalies tabs`
59. `Add CSV/Excel/PNG download buttons across all tabs`

### Phase 18 - Deployment preparation
60. `Add deployment_guide.md and inference pipeline for serving`
61. `Add Power BI DAX measures and page-by-page build guide`

### Phase 19 - Bug fixes
62. `Fix recursive CTE column reference error in SQL forecast query`
63. `Fix stray-quote syntax error in notebook build script`

### Phase 20 - Final polishing
64. `Update README with live demo section and final metrics`
65. `Final documentation pass and footer consistency check`

---

# PART 7 - GitHub Release

## v1.0.0 Release Notes

**Salary Intelligence Platform v1.0.0**

First full release. A complete, working analytics platform covering data
engineering, SQL analytics, statistics, machine learning, business
intelligence, and a live web app - built on 71,531 real salary records
across 94 countries and 12 role families (2020-2025).

### Features
- PostgreSQL star schema: 1 fact table, 9 dimensions, views, materialized
  views, functions, and triggers
- 125 analytical SQL queries across 11 theme files
- Full statistical testing suite: ANOVA, chi-square, Welch's t-test,
  Levene's test, confidence intervals, correlation analysis
- 6 ML modules: salary regression (R²=0.484), salary-band classification
  (75% within-one-band accuracy), content-based role/skill recommender,
  KMeans employee segmentation, Isolation Forest anomaly detection, and
  real SHAP explainability
- 17-page Power BI dashboard with a 6-file DAX measure pack
- 7-tab Streamlit app serving live predictions from the trained models
- 7 fully-executed Jupyter notebooks documenting the entire build process
- 20 documentation files, including a 100-insight business findings
  document and a full interview preparation guide

### Highlights
- Two raw source datasets investigated and found to share overlapping
  lineage - reconciled rather than naively merged, avoiding a
  double-counting bug before it happened
- A leakage-safe, cross-fitted target encoder measurably improved
  regression R² from 0.465 to 0.484
- Isolation Forest identified 682 rows a simple percentile-based outlier
  check would have missed entirely
- Every experiment - including the ones that didn't improve results (a
  class-balancing attempt, an indexing speed test) - is reported with its
  real, measured outcome

### Known limitations
- No true skills field in the source data - skill signals are mined from
  job title text only, documented as a proxy everywhere it's used
- Cost-of-living index is an illustrative placeholder, not a licensed API
- No education-level field anywhere in the source data
- Regression R²=0.484 means over half of real salary variance is left
  unexplained by the available features - the model is directionally
  useful, not precise
- Only 6 years of yearly data - not enough for a proper time-series
  forecasting model, so the current forecast uses a simpler recursive-CTE
  trend extrapolation instead

### Roadmap
- Deploy the Streamlit app publicly
- Replace the region-mapping dictionary with a licensed ISO reference table
- Apply ARIMA/Prophet once more years of historical data are available
- Add ordinal-aware classification for the salary-band model

---

# PART 8 - Resume Analysis

**Project title:** Salary Intelligence Platform
**One-line description:** End-to-end salary analytics platform - PostgreSQL warehouse, 125 SQL queries, 6 ML models, a 17-page Power BI dashboard, and a live Streamlit app, built on 71,531 real records across 94 countries.
**Tech stack:** Python, PostgreSQL, SQL, scikit-learn, SHAP, Power BI (DAX), Streamlit, pandas, scipy/statsmodels

## 3-bullet version
- Built an end-to-end salary analytics platform on 71,531 real records across 94 countries, from raw CSV reconciliation through a PostgreSQL star schema (1 fact + 9 dimensions) and 125 SQL queries covering window functions and recursive CTEs.
- Trained and evaluated 6 ML models (regression, classification, clustering, anomaly detection) with leakage-safe feature engineering, improving regression R² from 0.465 to 0.484 and adding real SHAP explainability.
- Delivered a 17-page Power BI dashboard (DAX) and a 7-tab Streamlit app serving live predictions from the trained models, backed by 20 documentation files and 7 executed Jupyter notebooks.

## 5-bullet version
- Designed and built a PostgreSQL star schema (1 fact table, 9 dimensions) from two raw salary datasets, first diagnosing and resolving overlapping data lineage between sources to prevent double-counting.
- Wrote 125 analytical SQL queries across window functions, recursive CTEs, hand-built pivots, and cohort analysis, organized into 11 business-themed files powering both the SQL layer and a Power BI dashboard.
- Ran a full statistical testing suite (ANOVA, chi-square, Welch's t-test, confidence intervals) and reported results honestly, including a non-significant remote-work pay effect that overturned an initial assumption.
- Built and compared 6 machine learning modules - salary regression (R²=0.484), salary-band classification (75% within-one-band accuracy), a content-based recommender, KMeans segmentation, Isolation Forest anomaly detection, and SHAP explainability - with every experiment's real result documented, including ones that didn't improve performance.
- Shipped a 17-page Power BI dashboard (6-file DAX measure pack) and a 7-tab Streamlit application serving live model predictions, supported by 20 documentation files covering architecture, statistics, and interview preparation.

## Premium FAANG-style version
- **Data Engineering:** Reconciled two overlapping raw salary datasets (71,531 combined records, 94 countries) into a normalized PostgreSQL star schema (1 fact table, 9 dimensions, indexes, materialized views, functions/triggers), preventing a silent double-counting bug that would have inflated every downstream metric.
- **Analytics:** Authored 125 production-style SQL queries (window functions, recursive CTEs, hand-built pivot tables, cohort analysis) across 11 business-themed modules, plus a full statistical validation suite (ANOVA, Welch's t-test, chi-square, 95% CIs) that surfaced and reported a counter-intuitive, non-significant remote-work pay finding rather than an assumed one.
- **Machine Learning:** Built and benchmarked 6 ML modules spanning supervised (regression R²=0.484, classification 75% within-one-band) and unsupervised (KMeans segmentation, Isolation Forest anomaly detection) methods; engineered a leakage-safe, cross-fitted target encoder that delivered a measured +0.019 R² improvement, and implemented real SHAP explainability alongside permutation importance for per-prediction interpretability.
- **BI & Product:** Delivered a 17-page Power BI dashboard driven by a 6-file DAX measure library, and a 7-tab Streamlit application exposing live inference from the trained model pipeline (salary prediction, band classification, segmentation, anomaly scoring) through a single deployment-ready serving class.
- **Engineering Rigor:** Documented every design decision and every negative experiment result (a class-balancing attempt that lowered macro-F1, a no-op indexing benchmark) across 20 documentation files and 7 fully-executed Jupyter notebooks, treating honest limitation-reporting as a first-class deliverable rather than an afterthought.

---

# PART 9 - Portfolio Project Page

## Project Overview
Salary Intelligence Platform is a full-stack analytics build that turns
two raw, overlapping salary datasets into a complete data product: a
PostgreSQL warehouse, a 125-query SQL analytics layer, a statistically
validated set of findings, six machine learning models, a 17-page Power
BI dashboard, and a live Streamlit app - all built the way a real
analytics team would build them, layer by layer, with every design
decision documented.

## Problem Statement
Salary information for data and analytics roles is scattered, inconsistent,
and usually presented as a single unverified number (one Glassdoor
figure, one recruiter's anecdote). There's no accessible, transparent,
end-to-end system that shows real salary data cleaned, warehoused,
statistically tested, modeled, and served back through an interactive
tool - with every limitation of the underlying data made visible instead
of hidden behind a polished dashboard.

## Business Objective
Build a system that lets someone answer "what does a [role] in [country]
at [experience level] actually get paid?" with real data, a stated
confidence level, and a transparent methodology - rather than a single
unverifiable number.

## Dataset
71,531 raw salary records (70,092 after outlier removal) across 94
countries and 12 role families, spanning work years 2020-2025, combined
from two sources: `fact_salary_unified.csv` (kept as the canonical
source) and `salaries_clean.csv` (kept as an independent benchmark set
after a quantitative join revealed heavy overlap between the two).

## Methodology
1. **Ingest & profile** both raw sources independently before touching
   either one.
2. **Clean & reconcile** - dedupe, impute what should be imputed, leave
   genuine unknowns as NULL, flag (never delete) outliers.
3. **Warehouse** - normalize into a PostgreSQL star schema.
4. **Analyze** - 125 SQL queries, then a full statistical testing suite.
5. **Model** - six ML modules, each with a documented rationale for the
   algorithm choice and a real, measured evaluation result.
6. **Serve** - a Power BI dashboard and a Streamlit app, both reading from
   the same underlying trained models and warehouse, so numbers never
   drift between the two.

## Architecture
Two raw CSVs → Python ETL (ingest, clean, build dimensions) → PostgreSQL
star schema → parallel SQL analytics and statistics layers → feature
store → six ML modules → Power BI + Streamlit presentation layers. Full
diagram in the project's `docs/architecture_diagram.md`.

## Pipeline
Ingestion → cleaning/reconciliation → dimension building → PostgreSQL
load → feature engineering → statistics → ML training → BI/app
deployment. Each stage is a separate, independently runnable script with
its own logging, so any single stage can be re-run without redoing the
whole pipeline.

## Features
A 40-column engineered feature store, including salary bands, title-mined
skill tags (explicitly labeled as a proxy, not a real skills field), a
cost-of-living index (explicitly labeled as an illustrative placeholder),
and composite scores (career growth, market opportunity, demand) - every
engineered metric documented with its formula and its honest limitations.

## ML Models
Salary regression (HistGradientBoosting, R²=0.484), salary-band
classification (75% within-one-adjacent-band accuracy), a content-based
role/skill recommendation engine, KMeans employee segmentation (4
personas, k chosen by silhouette score), Isolation Forest anomaly
detection (cross-validated against a simpler percentile-based flag), and
real SHAP explainability sitting alongside permutation importance.

## SQL
125 analytical queries across 11 theme files, covering window functions,
recursive CTEs (two separate use cases: a 3-year salary forecast and a
career-ladder simulation), hand-built pivot tables, cohort analysis, and
statistics-flavored SQL (z-scores, IQR outlier bounds, confidence
intervals) - all running against a proper star schema, not a flat table.

## Power BI
A 17-page executive/analytical dashboard built on 6 DAX measure files,
covering executive KPIs, salary/company/geographic/career intelligence,
market benchmarking and forecasting, ML explainability (SHAP,
segmentation, anomalies), and data quality.

## Streamlit
A 7-tab live application (Salary Predictor, Market Dashboards, Career &
Skills, Statistics, Segments & Anomalies, Model Insights, About & Data
Quality) that reads from the same trained models and reports as the
rest of the project, so every number the app shows is traceable back to
an actual pipeline run.

## Deployment
Streamlit Community Cloud for the live app; the PostgreSQL warehouse and
Power BI dashboard are built to run locally or against any hosted
Postgres instance. Full deployment steps in `docs/deployment_guide.md`.

## Challenges
Discovering the two raw sources shared overlapping lineage before it
caused silent double-counting; handling a large "Other"-bucketed role
category (rescued with a title-keyword classifier); confirming a
suspiciously low India salary figure was a real market effect and not a
currency-conversion bug; measuring (rather than assuming) whether a
class-balancing fix actually helped the classifier, and reporting the
result honestly when it didn't improve the metric that mattered most.

## Results
Regression R²=0.484 (up from 0.465 with a leakage-safe title encoding);
classification 75% within-one-adjacent-band accuracy; 4 KMeans personas
validated independently against SQL-layer geographic patterns; Isolation
Forest surfaced 682 rows a simple outlier rule would have missed
entirely; a statistically confirmed, non-obvious finding that
remote-work pay is not significantly different from on-site pay when
pooled across all roles (p=0.146).

## Lessons Learned
A surprising number deserves verification before "correction" - the
India salary figure looked like a bug and turned out to be real. Negative
or null results (a non-significant t-test, an experiment that didn't
improve a metric) are worth reporting with the same rigor as positive
ones; they're often more informative about what the data actually
supports.

## Future Improvements
Deploy the app publicly, replace the placeholder cost-of-living index
with a licensed API, apply a proper time-series model once more years of
data exist, and add ordinal-aware classification for the salary bands.

## Tech Stack
Python (pandas, scikit-learn, SHAP, scipy, statsmodels), PostgreSQL 16,
SQL, Power BI (DAX), Streamlit, Git.

---

# PART 10 - LinkedIn Project

## LinkedIn Featured Project (short card copy)
**Salary Intelligence Platform**
End-to-end analytics build on 71,531 real salary records across 94
countries: PostgreSQL warehouse, 125 SQL queries, 6 ML models (SHAP
explainability included), a 17-page Power BI dashboard, and a live
Streamlit app. [Live Demo] · [GitHub]

## LinkedIn Experience section entry
**Salary Intelligence Platform** (Personal Project)
Built a full-stack salary analytics platform covering data engineering,
SQL analytics, statistics, machine learning, and business intelligence.
Designed a PostgreSQL star schema from two raw, overlapping datasets;
wrote 125 SQL queries; ran a full statistical testing suite; trained and
evaluated 6 ML models including regression, classification, clustering,
and anomaly detection with real SHAP explainability; delivered a 17-page
Power BI dashboard and a 7-tab Streamlit application serving live model
predictions.

## LinkedIn Projects section entry
**Salary Intelligence Platform**
*Python · PostgreSQL · SQL · scikit-learn · SHAP · Power BI · Streamlit*
A complete analytics pipeline built on 71,531 real salary records across
94 countries - from raw data reconciliation through a normalized data
warehouse, 125 SQL queries, statistical hypothesis testing, six machine
learning models, and a 17-page Power BI dashboard, to a live Streamlit
application. Every model metric and every experiment's real result -
including the ones that didn't improve performance - is documented
honestly.
[View on GitHub] [Live Demo]

## LinkedIn post announcing the project

I just finished building an end-to-end salary analytics platform, and I
wanted to share it because I built it the way I'd actually want to build
something at a real job - not just a notebook with a few charts.

It starts with two raw salary datasets (71,531 combined records, 94
countries). Before merging them, I checked whether they overlapped - they
did, heavily - so I kept one as canonical and the other as an independent
benchmark instead of silently double-counting rows.

From there: a proper PostgreSQL star schema, 125 SQL queries (window
functions, recursive CTEs, hand-built pivots), a full statistical testing
suite, and six ML models - regression, classification, a recommendation
engine, KMeans segmentation, Isolation Forest anomaly detection, and real
SHAP explainability.

The part I'm most proud of isn't a metric - it's that I reported the
results I didn't expect instead of hiding them. Remote-work pay turned
out to be statistically no different from on-site pay when pooled across
every role (p=0.146). A class-balancing experiment on the classifier
actually made the headline metric worse, so I didn't ship it, and I wrote
up why.

Everything is documented, including 7 fully-executed notebooks and a
17-page Power BI dashboard on top of it all, plus a live Streamlit app.

Link to the repo and live demo in the comments. Open to feedback, and
happy to walk through any of the design decisions.

#DataScience #MachineLearning #SQL #PowerBI #PostgreSQL #Streamlit #Portfolio

---

# PART 11 - Interview Preparation

## Project introduction, by length

**30 seconds:**
"I built an end-to-end salary analytics platform on 71,531 real salary
records across 94 countries. It goes from raw data cleaning through a
PostgreSQL warehouse, 125 SQL queries, statistical testing, six ML
models, and a Power BI dashboard, to a live Streamlit app. The thing I'd
highlight is that I reported every result honestly, including a
non-significant finding and a model tweak that didn't help - not just
the wins."

**1 minute:**
Add: "I started with two raw datasets and discovered before merging them
that they shared a lot of overlapping data - so instead of concatenating
them and double-counting, I kept one as the canonical source and the
other as an independent validation set. I built a proper star schema in
PostgreSQL rather than just working out of a flat CSV, and I wrote 125
SQL queries covering things like recursive CTEs and hand-built pivot
tables. For the ML side, my regression model gets an R² of about 0.48,
and I improved that from 0.465 by adding a leakage-safe target encoding
for job titles - I tested for leakage explicitly rather than assuming it
was fine."

**2 minutes:**
Add: "One finding I want to call out specifically: I initially assumed
remote roles would pay more, ran a proper Welch's t-test, and found the
pooled effect wasn't statistically significant at all (p=0.146) - it
actually flips sign depending on the specific role family. I built the
whole reporting layer, both the SQL queries and the Streamlit charts, to
always slice remote-pay comparisons by role instead of showing one
misleading blanket number. I also added an unsupervised layer beyond
prediction - KMeans found four real personas in the data that
independently line up with patterns the SQL layer already showed, and
Isolation Forest caught 682 rows that a simple percentile-based outlier
check would have completely missed."

**5 minutes:**
Add a walkthrough of the architecture (raw CSVs → ETL → warehouse → SQL/
stats/ML → Power BI/Streamlit), one specific SQL technique (the recursive
CTE forecast), one specific ML decision (why HistGradientBoosting over
XGBoost - built without it installed, algorithmically similar, and
`ml_utils.py`'s model dict is structured so swapping it in later is a
one-line change), and close with the honest limitations section (no real
skills field, cost-of-living is a placeholder, R²=0.48 means over half
the variance is unexplained) - ending on limitations deliberately, since
it signals the interview is over on your terms, having proactively
covered what they'd otherwise have to dig for.

## Architecture explanation
Two raw CSVs get profiled and reconciled independently, loaded into a
PostgreSQL star schema (1 fact table, 9 dimensions), queried by 125 SQL
scripts, and fed into a Python feature store that powers both the
statistics layer and six ML models. Power BI and Streamlit both sit on
top of the same warehouse and models, so the two presentation layers
never show different numbers for the same question.

## Dataset explanation
71,531 raw rows from two sources with overlapping lineage - handled by
keeping one canonical and one as an independent benchmark. Real,
self-reported and scraped salary data, not synthetic. Every column's
cleaning decision is documented in `docs/data_dictionary.md`.

## Feature engineering explanation
A 40-column feature store: salary bands, title-mined skill tags (proxy,
documented as such), a cost-of-living index (illustrative placeholder,
documented as such), and composite scores like career growth and market
opportunity. Every engineered feature has a formula and a caveat written
down, not just a name.

## EDA explanation
Real hypothesis testing, not just plots - ANOVA (role family and
experience level both significant drivers), chi-square (experience level
and remote status are associated, but weakly), Welch's t-test (remote pay
not significant pooled), Levene's test (variance, not just averages),
confidence intervals, and correlation analysis. D'Agostino's K² used
instead of Shapiro-Wilk specifically because Shapiro-Wilk becomes
unreliable at this sample size.

## Model explanation
Regression: HistGradientBoostingRegressor, R²=0.484, improved via a
cross-fitted target encoder for job title. Classification: a salary-band
classifier, 75% within-one-adjacent-band. Segmentation: KMeans, k=4
chosen by silhouette score. Anomaly detection: Isolation Forest,
contamination matched to the ETL's own 1%-outlier rate for comparability.

## Evaluation explanation
Every model's real, measured metric is reported, including negative
results: class-balanced weighting improved minority-class recall but
lowered macro-F1, so it wasn't shipped - both numbers are documented.
Leakage was checked explicitly by comparing a "raw" feature set against
one including target-encoded title, and the gap (0.465 vs 0.484) was
small enough to trust and large enough to ship.

## Deployment explanation
A single `SalaryIntelligenceInference` class in `ml/07_inference_pipeline.py`
loads every trained model once and serves all four ML outputs (salary
prediction, band, segment, anomaly check) from one call - this is what
the Streamlit app imports, so the app has zero model-loading logic of its
own.

## Business impact
Gives a transparent, statistically grounded answer to "what should this
role actually pay" instead of one unverifiable number, with the model's
real confidence level stated rather than implied.

## Trade-offs
HistGradientBoosting over XGBoost/LightGBm (built without them installed,
algorithmically similar, one-line swap available later); KMeans over
DBSCAN/hierarchical (speed and interpretability over marginally better
internal scores); unweighted classifier over class-balanced (macro-F1 was
the priority metric, and balancing lowered it despite helping recall).

## Challenges
Overlapping raw source lineage, a large mis-bucketed "Other" role
category, a suspiciously low India salary figure that turned out to be
real (verified against the actual INR/USD rate), and a recursive-CTE
column reference bug caught and fixed during notebook building.

## Mistakes
Initially assumed remote work would show a pay premium - the data didn't
support that as a blanket claim, so the assumption was dropped and the
real, more nuanced finding (role-dependent, not significant when pooled)
was reported instead.

## Future improvements
Deploy publicly, replace the placeholder cost-of-living index, apply a
real time-series model with more years of data, add ordinal-aware
classification.

## Why these algorithms?
Answered per-model above - every choice has a stated reason, not just
"this is what I know."

## Why not other algorithms?
XGBoost/LightGBM: not installed at build time, and sklearn's
HistGradientBoosting is the same algorithm family. DBSCAN/hierarchical
clustering: more flexible cluster shapes, but less interpretable centers
for a business audience. SMOTE/oversampling for classification: not
tried - class-weighting was tried instead and the negative result
reported directly.

## SQL questions to expect
"Walk me through a window function you used." "What's the recursive CTE
actually doing?" "How do you pivot in Postgres without a PIVOT keyword?"
"How would you find an outlier in pure SQL?" All answered with real
examples in `docs/interview_questions.md`.

## Power BI questions to expect
"How is the data model structured?" (star schema, imported not
DirectQuery). "Walk me through a DAX measure." (e.g. `Market
Competitiveness Index`). "How do the ML results get into Power BI?"
(imported as small supporting tables from `ml/reports/`, not recomputed
in DAX).

## Streamlit questions to expect
"How does the app avoid drifting from the model results?" (reads directly
from JSON/CSV report files the training scripts wrote, never hardcoded).
"How do downloads work without a backend?" (in-memory buffers, no temp
files). "Why session-state bookmarks instead of a database?" (scope of a
demo app didn't justify the extra infrastructure).

## Python questions to expect
"How did you handle the nullable experience_level column going into
KMeans?" (median imputation, explicitly logged). "How do you avoid
recomputing expensive operations on every Streamlit interaction?"
(`@st.cache_data`/`@st.cache_resource`).

## ML questions to expect
"Your R² is only 0.48 - is that a problem?" "How did you check for data
leakage?" "Why is your classification accuracy only 38.8%?" (answer with
the 75% within-one-band reframe). All covered in depth in
`docs/interview_questions.md`.

## Statistics questions to expect
"Why D'Agostino's K² instead of Shapiro-Wilk?" "What's the difference
between a p-value and an effect size, and why do you report both?" "Why
three different outlier definitions instead of one?"

## Behavioral questions related to this project
"Tell me about a time you found something unexpected in your data and how
you handled it." (the India salary figure, or the source-overlap
discovery). "Tell me about a time an experiment didn't work." (the
class-balancing attempt). "How do you decide when a project is done?"
(when every claim is backed by a measured result and every limitation is
documented, not when every metric looks good).

---

# PART 12 - ATS Keywords

## Programming
Python, SQL, PL/pgSQL, Git, Jupyter Notebook, object-oriented programming, virtual environments

## Machine Learning
scikit-learn, regression, classification, clustering, KMeans, Isolation Forest, anomaly detection, HistGradientBoosting, cross-validation, hyperparameter tuning, feature engineering, target encoding, permutation importance, model evaluation, confusion matrix, R-squared, F1 score, ROC-AUC

## AI
SHAP, explainable AI (XAI), model interpretability, feature importance

## Analytics
exploratory data analysis (EDA), hypothesis testing, ANOVA, chi-square test, t-test, correlation analysis, confidence intervals, effect size, statistical significance, descriptive statistics, cohort analysis, outlier detection

## Visualization
Power BI, DAX, Streamlit, Plotly, matplotlib, seaborn, dashboard design, data storytelling

## Cloud
Streamlit Community Cloud (deployment target - update if deployed elsewhere, e.g. AWS/Azure/GCP)

## Databases
PostgreSQL, SQL, star schema, data warehousing, dimensional modeling, window functions, recursive CTEs, materialized views, indexing, stored procedures, triggers, ETL, data pipelines

## Deployment
Streamlit, application deployment, model serving, inference pipeline, environment configuration

## Libraries
pandas, NumPy, scikit-learn, SHAP, scipy, statsmodels, matplotlib, seaborn, Plotly, psycopg2/SQLAlchemy, openpyxl, kaleido

## Business
business intelligence, KPI reporting, compensation analysis, market benchmarking, data-driven decision making, stakeholder reporting, business requirements documentation

---

# PART 13 - Skills

Ranked by demonstrated depth in this project, grouped by level:

## Advanced
- SQL (window functions, recursive CTEs, materialized views, hand-built pivots, stored procedures/triggers)
- Data warehouse design (star schema, dimensional modeling)
- Statistical hypothesis testing (ANOVA, chi-square, t-tests, effect sizes, confidence intervals, choosing the right test for sample size)
- Machine learning model evaluation and leakage prevention (cross-fitted target encoding, explicit leakage checks)
- Model explainability (SHAP, permutation importance, and knowing when to use which)
- Technical documentation and honest limitation-reporting

## Intermediate
- Python data engineering (pandas-based ETL, validation, logging)
- Unsupervised learning (KMeans clustering with principled k-selection, Isolation Forest)
- Power BI / DAX measure design
- Streamlit application development (multi-tab apps, caching, session state, file export)
- Feature engineering (composite scores, proxy metrics, documented caveats)

## Beginner (present but not the project's focus)
- Cloud deployment (currently scoped to Streamlit Community Cloud only - no multi-cloud or containerized deployment demonstrated yet)
- Automated testing (no formal test suite in this project - noted directly in `docs/developer_guide.md` rather than implied)
- CI/CD (not implemented)

---

# PART 14 - Project Impact

## What makes this project impressive
It's not the individual pieces (a lot of portfolios have SQL, or ML, or a
dashboard) - it's that every layer actually connects to the others. The
Power BI dashboard and the Streamlit app read the same warehouse and the
same trained models, so there's no risk of the two telling different
stories. And it's the honesty: reporting a non-significant result and a
failed experiment is a much stronger signal of real technical judgment
than a portfolio where every single metric looks like a win.

## Why recruiters would shortlist it
Concrete, checkable numbers throughout (not "improved accuracy" but "R²
0.465 → 0.484"), a full stack that maps directly onto multiple job
descriptions at once (Data Analyst, Analytics Engineer, Data Scientist,
BI Developer, ML Engineer), and visible proof of independent judgment
(the source-overlap discovery, the India salary verification) rather than
just tutorial-following.

## What makes it different from ordinary GitHub projects
Most portfolio projects stop at "load data, make a model, plot a chart."
This one has a real warehouse (not a CSV pretending to be a database), a
genuinely large SQL layer (125 queries, not 5-10), an unsupervised ML
layer most portfolios skip entirely (segmentation, anomaly detection),
and a documented negative-result culture (failed experiments reported,
not hidden) that's rare even in professional codebases.

## Strongest engineering aspects
The star schema design, the leakage-safe cross-fitted target encoding,
the deployment-ready single inference class that both prevents
model-loading duplication and keeps the app in sync with the models, and
the fact that every report the app/BI layer reads comes from an actual
script run - nothing hardcoded.

## Strongest analytics aspects
The statistical rigor (right test for the right situation, effect sizes
reported alongside p-values, three different and clearly distinguished
definitions of "outlier"), and the 100-insight business findings
document that ties every technical result back to a real business
implication.

---

# PART 15 - Portfolio Rating

For each company, an honest read of whether this project would help, and
for which role(s) it's most relevant to.

**Google** - Helps for Data Analyst / Analytics Engineer screens; the SQL
depth and statistical rigor are the strongest signal. Less directly
relevant to an ML Engineer role at Google's scale (this project's ML is
solid but classical/tabular, not deep learning or large-scale systems).

**Microsoft** - Strong fit, especially for BI Developer / Data Analyst
roles given the Power BI + DAX depth (17 pages, 6 DAX files) - this is
one of the more Microsoft-stack-aligned projects a candidate could show.

**Amazon** - Helps for Data Analyst / Analytics Engineer / BI Engineer
bar-raiser conversations; the "measure everything, report honestly"
approach maps well to Amazon's data-driven decision-making leadership
principle when discussed in an interview.

**Deloitte / EY / PwC / Accenture** - Strong fit for Data
Analyst/Analytics Consultant tracks - these firms value the business
translation layer (the 100-insight document, the plain-language stats
explanations) as much as the raw technical depth.

**Flipkart / Walmart Global Tech** - Good fit for Data Analyst /
Analytics Engineer roles; the geographic/market-benchmarking angle (India
deep-dive, country-level analysis) is a natural talking point for
India-market-facing teams specifically.

**Top AI Startup** - Helps most for a Data Scientist / Analytics Engineer
generalist role at a small team, where being able to independently own an
entire pipeline (not just the modeling piece) is valued more than deep
specialization in one area.

## Role fit summary

| Role | Fit | Why |
|---|---|---|
| Data Analyst | Excellent | SQL depth, statistics, business insights document |
| Business Analyst | Strong | 100-insight document maps directly to this role's deliverables |
| Data Scientist | Strong | Full ML lifecycle, real leakage checks, honest evaluation |
| ML Engineer | Moderate | Solid classical ML + deployment class, but no deep learning, no MLOps/CI pipeline |
| AI Engineer | Moderate | SHAP/explainability is relevant; no LLM or generative AI work in this project |
| Analytics Engineer | Excellent | Star schema, warehouse design, 125-query SQL layer is squarely this role |
| BI Developer | Excellent | 17-page Power BI report, 6 DAX files, page-by-page build documentation |

---

# PART 16 - Final Scorecard

| Category | Score /100 | Notes |
|---|---|---|
| GitHub presentation | 82 | Strong once live demo links are filled in; currently held back by placeholders |
| Resume readiness | 90 | Real, specific, measurable bullets ready to use as-is |
| Portfolio readiness | 85 | Content is complete; needs real screenshots/GIF for full visual proof |
| Interview readiness | 92 | Deep, rehearsed, honest answers across every technical area |
| Documentation | 95 | 20 docs, all cross-referenced, all footer-consistent, no gaps found |
| Engineering (ETL/pipeline design) | 88 | Real validation, logging, and an actually resolved data-lineage issue |
| Analytics (SQL/statistics) | 92 | 125 queries, full hypothesis-testing suite, right-test-for-the-situation judgment throughout |
| Machine Learning | 87 | Six real modules, leakage-checked, honestly evaluated; capped slightly by R²=0.484 being a real (not exaggerated) ceiling |
| SQL | 93 | Breadth (window functions, recursive CTEs, pivots) and depth (125 queries) both strong |
| Power BI | 85 | 17-page spec with real DAX; not yet verified inside an actual live .pbix file by a reviewer |
| Deployment | 70 | Inference pipeline and deployment guide exist; app is not yet actually deployed live |
| Code quality | 88 | Consistent style, real docstrings explaining why not just what, honest dead-end reporting |
| Architecture | 90 | Star schema + layered pipeline is well-designed, not just adequate |
| **Overall portfolio value** | **88** | One of the stronger self-directed portfolio projects across data engineering, analytics, ML, and BI - the main remaining gap is finishing the live deployment, not the underlying work |

**Single highest-leverage next step:** deploy the Streamlit app and fill
in the three placeholder links in the README (live app, `.pbix`, demo
video/GIF). Every other category already scores well above 80; visual
proof and live deployment are the only things capping the overall score.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
