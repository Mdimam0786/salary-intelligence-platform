# Developer Guide

This is the guide for actually working on this codebase - adding a new
query, a new model, a new dashboard page, or a new data source. If you
just want to run the project as-is, use `docs/how_to_run.md` instead.

## Pipeline dependency order

Everything runs in this order. Each stage needs the previous stage's
output already on disk:

```
src/etl/01_ingest_raw.py
        ↓
src/etl/02_clean_and_reconcile.py
        ↓
src/etl/03_build_dimensions.py
        ↓
src/etl/04_load_warehouse_postgres.py   (needs PostgreSQL running)
        ↓
src/etl/05_feature_engineering.py       (writes feature_store.csv)
        ↓
    ┌───┴──────────────────────┐
    ↓                          ↓
ml/01 through ml/07     src/analysis/statistics_report.py
    ↓                          ↓
streamlit_app/app.py  ←────────┘
```

`sql/queries/*.sql` runs against the PostgreSQL warehouse independently
of the ML layer - it only needs step 04 to have run.

## Adding a new SQL query

1. Decide which of the 11 theme files it belongs to (see
   `docs/sql_guide.md`), or start a new file if it's a genuinely new
   theme - follow the `NN_theme_name.sql` naming pattern.
2. Query against `vw_salary_enriched`, not the raw fact table directly,
   unless you specifically need the raw foreign keys.
3. Number it as the next `-- QNN:` in sequence and add one line of
   business-purpose comment before the query, matching the style of the
   queries already in that file.
4. Update the count in `sql/queries/README.md`'s summary table.

## Adding a new ML model

1. Follow the numbering convention - the next model gets `ml/08_....py`.
2. Reuse `ml/ml_utils.py` for feature-set selection instead of
   redefining numeric/categorical column lists locally - that's the
   whole reason that file exists, to keep every script's feature logic
   in one place.
3. Save the trained model to `ml/models/` as a `.joblib` file, and any
   plots/metrics/comparison tables to `ml/reports/`.
4. If the model should be callable from the Streamlit app, add a method
   to `SalaryIntelligenceInference` in `ml/07_inference_pipeline.py`
   rather than loading the model directly inside `app.py` - that class
   exists specifically so the app never has to know how a model works
   internally.
5. Write up the model in `docs/ml_model_card.md` using the same format
   as the existing sections: what it does, why that algorithm and not an
   alternative, what the real measured result was, and what was tried
   but didn't ship (if anything).

## Adding a new Streamlit tab

1. Add the tab to the `st.tabs([...])` call near the top of `app.py`.
2. Use the shared components from `theme.py` (`section_header`,
   `card_title`, `kpi_row`, `badge`, `confidence_meter`) instead of
   writing new inline HTML/CSS - that keeps every page visually
   consistent without duplicating style rules.
3. Wrap any table you show in `download_row(dataframe, filename,
   unique_key)` if it's something a user would plausibly want to export.
4. Check any report file with `.exists()` before reading it, and show a
   clear "run this script first" message if it's missing - never let the
   app crash with a raw Python traceback on a fresh clone.

## Adding a new data source

1. Add the raw extract to `data/raw/`.
2. Extend `src/etl/01_ingest_raw.py` to profile it (row count, column
   types, obvious quality issues) before touching the cleaning logic.
3. Add reconciliation rules to `02_clean_and_reconcile.py` - decide
   explicitly whether the new source gets merged into the main fact table
   or kept as a separate benchmark set (see how `salaries_clean.csv` was
   handled, documented in `docs/data_dictionary.md`, for the reasoning
   behind that kind of decision).
4. If the source needs a new dimension (e.g. education level, industry),
   add it to `03_build_dimensions.py` and the corresponding `CREATE TABLE`
   in `sql/ddl/01_create_schema_and_dims.sql` - the star schema is built
   to support adding a dimension without reworking the fact table.

## Code style notes

- Every script has a module-level docstring explaining WHY it exists and
  WHAT decision it represents, not just what it technically does - keep
  that pattern for any new script.
- Numbers in comments should be real, checked numbers, not rounded
  guesses - re-run the script and copy the actual output rather than
  estimating.
- If you try something and it doesn't improve the result, say so and keep
  the original - see the classification class-weighting experiment in
  `ml/02_salary_classification.py` for the pattern. A documented dead end
  is more useful to a future reader than a silently deleted one.

## Testing changes locally

There's no formal test suite in this project - it's a portfolio/learning
project, not a production service. The practical check for any change is:
run the affected script end-to-end and confirm it completes without
errors, then run `streamlit run streamlit_app/app.py` and click through
every tab that touches the part you changed.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
