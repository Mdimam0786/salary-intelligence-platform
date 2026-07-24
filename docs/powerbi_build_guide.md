# Power BI Build Guide

I don't have Power BI Desktop installed on this machine (it's Windows/Mac
only), so I wrote this as a full spec instead - the exact model setup,
every DAX measure (in `powerbi/dax/`), and a page-by-page build plan, so
that actually assembling it on my laptop later is mechanical instead of a
from-scratch design exercise.

## 1. Connect & load the data model

**Get Data → PostgreSQL database** → server `localhost`, database `salary_dw`.
Import (not DirectQuery - 71.5K rows is small enough that Import mode gives
far better performance and full DAX support) these tables:

- All 9 `dim_*` tables
- `fact_salary`
- `mv_role_region_year_stats` (pre-aggregated - use for the heavier
  cross-filtered visuals so they don't recompute percentiles live)

**Do NOT import `vw_salary_enriched`** as a single flat table for the main
model - it defeats the star schema and bloats VertiPaq memory. It's useful
only as a quick ad-hoc query source outside the model.

## 2. Relationships

Power BI should auto-detect all 9 one-to-many relationships from `fact_salary`
(the "many" side) to each `dim_*` table (the "one" side) via the `*_key`
columns. Verify in Model view that:
- All relationships are **1:*** and **single-direction** (dim → fact)
- `dim_experience` → `fact_salary` is the one relationship that must allow
  blanks (92 rows have a NULL `experience_key` - documented in Phase 2)

## 3. Load the DAX measures

Create a dedicated **Measures** table (Modeling → New Table → `Measures =
{BLANK()}`, then hide the auto column) and paste in every measure from
`powerbi/dax/01_base_measures.dax` through `06_advanced_analytics_and_ml_ops.dax`,
in that order (later files reference earlier measures). Note that
`06_advanced_analytics_and_ml_ops.dax` has two calculated COLUMNS
(`Salary Band`, `Salary Z-Score`) mixed in with the measures - those two
go directly on the `fact_salary` table, not the Measures table, since they
need per-row context.

## 4. Field Parameters

Modeling tab → **New parameter → Fields**. Build two:
- **KPI Selector**: `Median Salary`, `Average Salary`, `Market Health Index`,
  `YoY Growth %` - drives the Executive Overview's dynamic KPI card.
- **Metric Selector** (for charts): `Median Salary`, `Total Observations
  (Clean)`, `Remote Premium %` - lets one chart visual swap its Y-axis
  metric via a slicer instead of building 3 near-duplicate charts.

## 5. Calculation Groups (optional, needs an external tool)

Power BI Desktop's UI cannot create calculation groups natively - you need
**Tabular Editor** (free, community version) connected to the same file.
If you want them: create a "Time Calculation" calculation group with items
for *Current*, *YoY Growth*, *3Y Moving Avg* so any base measure can be
wrapped without duplicating it three times. This is called out as optional
and tool-dependent rather than assumed available, since it's the one piece
of this guide that needs something beyond Power BI Desktop itself.

## 6. Bookmarks, buttons, tooltips, drill-through - general pattern

- **Navigation**: build one nav bar (buttons + bookmarks) on a hidden
  "Template" page, then copy that page as the starting point for all 17
  pages so navigation stays visually consistent.
- **Tooltips**: build 2-3 small "tooltip pages" (page size = Tooltip) showing
  a mini trend chart; assign them as the tooltip for KPI cards on the
  Executive Overview and Salary Intelligence pages.
- **Drill-through**: set up one drill-through page ("Role Detail") filtered
  by `role_family`, reachable by right-click from any chart that has role on
  its axis - this single drill-through page serves pages 2, 4, 5, 8.

---

## Page-by-page build spec

Each page follows the brief's required structure: **Objective → Insights →
Recommendations → Conclusion** (a text box on each page, not just visuals).

### 1. Executive Overview
**Objective**: one-glance market health snapshot.
**Visuals**: KPI cards (Field-Parameter-driven `Selected KPI Value`), a
Market Health Index trend line, a filled map (median salary by country), a
Top-5-roles bar chart.
**Key measures**: `Market Health Index`, `Median Salary`, `YoY Growth %`.

### 2. Global Market Intelligence
**Objective**: how the market is moving worldwide.
**Visuals**: line chart (Median Salary 3Y Moving Avg by year), small
multiples by region, ribbon chart (role_family rank changes over years -
mirrors Phase 3 Q41).
**Key measures**: `Median Salary 3Y Moving Avg`, `Headcount YoY Growth %`.

### 3. India Market Intelligence
**Objective**: dedicated India deep-dive (per project brief).
**Visuals**: filter page to `country = "IN"`; city-level matrix, role
salary bars, Naukri-source mix donut (`data_source`).
**Key measures**: same base measures, pre-filtered.

### 4. Salary Intelligence
**Objective**: what does pay actually look like.
**Visuals**: histogram (salary_band on X, count on Y), box-plot-style
visual (min/P25/median/P75/max via a custom visual or a line-and-clustered-
column approximation), `Skew Indicator` KPI card.
**Key measures**: `Median Salary`, `P25/P75/P90 Salary`, `Skew Indicator`.

### 5. Skill Intelligence
**Objective**: which title-keyword tags carry the highest premium
(clearly labeled as a title-mined proxy, per Phase 5's documented caveat -
carry that caveat into the page's text box, don't drop it here).
**Visuals**: bar chart of tag `premium_pct` (from `skill_tag_premiums.csv`,
imported as its own small table), filtered to `reliable_n_ge_100 = TRUE`.

### 6. Company Intelligence
**Objective**: how company size affects pay.
**Visuals**: `Company Size Premium %` KPI, clustered bar (salary by
company_size x experience_level).

### 7. Geographic Intelligence
**Objective**: country/region/city patterns.
**Visuals**: filled map, `Market Competitiveness Index` heatmap matrix
(country x role_family).

### 8. Career Intelligence
**Objective**: progression and remote-work effects.
**Visuals**: `Career Growth Score (DAX)` bar by role, remote-status
box-plot-style comparison **sliced by role family** (per the Phase 4 finding
that the pooled remote effect is NOT significant - never show one blanket
remote-premium number here).

### 9. ML Explainability
**Objective**: surface the full ML layer results directly in BI - not just
the regression/classification metrics, but real explainability.
**Visuals**: import `ml/reports/salary_regression_report.json` (via Power
Query JSON parsing) as a small table for the model comparison card;
import `ml/reports/confusion_matrix.csv` as a matrix visual; static images
of `feature_importance.png`, `shap_summary_plot.png`, and
`shap_importance_bar.png` (Insert → Image) side by side, with a text box
explaining the difference between permutation importance (global,
model-agnostic) and SHAP (per-row, exact for tree models) - see
`docs/ml_model_card.md` sections 3 and 6 for the wording.
**Key measures**: `Top SHAP Feature` (from `06_advanced_analytics_and_ml_ops.dax`).
**Text box must state the real R² (~0.484) and why**, not a rounded-up
version - this page is exactly where an interviewer will look first.

### 10. Salary Prediction Simulator
**Objective**: interactive "what would I earn" tool.
**Note on scope**: true interactive scoring against the saved `.joblib`
model isn't possible natively in Power BI. Two honest options: (a) use
Power BI's **Key Influencers** visual against `fact_salary` for a
model-free interactive exploration, or (b) point users to the Streamlit app
(Phase 9) for the real model-backed simulator, and use this page as a
lighter-weight "explore scenarios against historical medians" tool using
slicers + the `Measures` table. Recommend (b) - don't fake a live model
call this page can't actually make.

### 11. Recruiter Dashboard
**Objective**: benchmark an offer (mirrors Phase 3 SQL Q76).
**Visuals**: slicers for role/country/experience, KPI cards for
P25/Median/P75 (`P25 Salary`, `Median Salary`, `P75 Salary`).

### 12. Job Seeker Dashboard
**Objective**: "what's my market value" (mirrors Phase 3 SQL Q77).
**Visuals**: self-select slicers, comparison cards (current level vs. next
level vs. remote vs. large company), using the same premium measures from
`04_premiums_and_indices.dax`.

### 13. Executive KPI Dashboard
**Objective**: single-page leadership summary.
**Visuals**: all core KPI cards in one dense grid - `Market Health Index`,
`Median Salary`, `YoY Growth %`, `Remote Premium %`, `Outlier %`.

### 14. Data Quality Dashboard
**Objective**: is the data trustworthy (mirrors Phase 3 SQL Q74/Q75).
**Visuals**: `Outlier %` by `data_source` matrix, missing-experience count
card, measurement-type mix stacked bar over years. **Import this page's
numbers directly from `data/quality_reports/` and `ml/reports/` where
possible** so the dashboard and the actual pipeline output can't drift.

### 15. Segments & Anomalies
**Objective**: surface the unsupervised ML layer (KMeans personas,
Isolation Forest) directly in BI, matching the Streamlit app's tab of the
same name.
**Visuals**: import `ml/reports/segmentation_cluster_profiles.csv` as the
`Segments` table (see `06_advanced_analytics_and_ml_ops.dax`) and build a
card per persona (name, headcount, median salary); a static image of
`segmentation_pca_scatter.png`; a table of the top 25 rows from
`ml/reports/anomaly_detection_top_rows.csv` for a data-quality reviewer to
work through directly inside Power BI instead of switching to the app.
**Key measures**: `Persona Count`, `ML-Flagged Anomaly Count`.

### 16. Market Trends & Forecasting
**Objective**: where the market has been, and a transparent, simple
projection of where it's headed - explicitly not a black-box time-series
model (see `docs/ml_model_card.md` for why one wasn't built).
**Visuals**: year-over-year headcount and median-salary trend lines;
a table sourced from SQL Q69's 3-year role-family forecast and Q119's
experience-ladder projection (both recursive CTEs - run them and import
the result as a static reference table, since Power BI's DAX doesn't have
a native recursive-CTE equivalent); a cohort-analysis matrix (role_family
x years-since-cohort-start, mirrors SQL Q88).
**Key measures**: `YoY Growth %`, `Median Salary 3Y Moving Avg`.

### 17. Career & Skill Recommendations
**Objective**: mirrors the Streamlit app's Career & Skills tab inside BI,
for an audience that lives in Power BI day-to-day and won't switch tools.
**Visuals**: slicers for current role/country/experience level; a table of
recommended role families ranked by `uplift_pct` (same logic as the
Streamlit tab, computed as a measure comparing `[Median Salary]` sliced by
role against the slicer-selected role's median); the skill-tag premium
bar chart from `skill_tag_premiums.csv`, same as page 5 but paired here
with the role recommendations for a single "what should I do next" page.
**Key measures**: `Market Competitiveness Index`, `Career Growth Score (DAX)`.

---

## A note on honesty for this phase

I wrote the full DAX pack and this page-by-page spec without actually being
able to open Power BI on this machine, so I'm treating every DAX formula
here as a strong first draft. When I do build this for real, I'll paste
each measure in and expect I'll need to fix a few syntax quirks along the
way (DAX has some function names that changed between Power BI versions).

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
