# Power BI Assets

- **`dax/`** - 6 DAX files, paste in order into a single `Measures` table:
  1. `01_base_measures.dax` - row counts, median/average/percentiles, skew indicator
  2. `02_time_intelligence.dax` - YoY growth, 3-year moving average, Market Health Index
  3. `03_ranking_and_topn.dax` - dynamic ranking, dynamic Top-N, Field Parameter pattern
  4. `04_premiums_and_indices.dax` - remote/experience/company premiums, competitiveness index, demand score
  5. `05_market_share_and_variance.dax` - market share, contribution %, variance vs. benchmark
  6. `06_advanced_analytics_and_ml_ops.dax` - salary bands, company/employment intelligence, IQR/z-score/CI measures, and ML ops cards fed from `ml/reports/` (segmentation, anomaly detection, SHAP)

- **Full build instructions**: `docs/powerbi_build_guide.md` - data model
  setup, relationships, Field Parameters, calculation groups (needs Tabular
  Editor - noted as optional/external), and a page-by-page spec for all 17
  dashboard pages from the project brief.

## Quick start

1. Power BI Desktop → Get Data → PostgreSQL → `salary_dw` → import all
   `dim_*` tables + `fact_salary` + `mv_role_region_year_stats`.
2. Create a `Measures` table, paste in all 6 `.dax` files' contents (note:
   `Salary Band` and `Salary Z-Score` in file 06 are calculated COLUMNS on
   `fact_salary`, not measures - see the build guide, section 3).
3. Import the small ML support tables for page 15: `ml/reports/segmentation_cluster_profiles.csv`,
   `ml/reports/anomaly_detection_report.json` (flattened), and
   `ml/reports/shap_feature_importance.csv`.
4. Follow `docs/powerbi_build_guide.md` page-by-page.

If any DAX formula throws a syntax error on your machine, it's worth
double-checking against `docs/powerbi_build_guide.md` first - most issues
come down to a column name not matching exactly what got imported.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
