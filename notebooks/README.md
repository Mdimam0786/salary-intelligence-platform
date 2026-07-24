# Notebooks - Development Journey

Seven notebooks that walk through the whole project in the order I actually
built it: load and clean the raw data, explore it statistically, build the
warehouse, query it in SQL, engineer features, train the core models, then
add the unsupervised layer (segmentation, anomaly detection, real SHAP
explainability) on top. Every notebook is fully executed already - real
output, real numbers, real charts baked in - so you can open any of them in
Jupyter, VS Code, or straight on GitHub and read top to bottom without
re-running anything. All the figures are also saved individually in
`figures/` so I can reuse them in slides or a README without re-generating
anything.

| # | Notebook | Covers | Headline result |
|---|---|---|---|
| 00 | `00_data_loading_and_cleaning.ipynb` | Loading both raw datasets, discovering their overlapping lineage, cleaning, deduplication, outlier flagging | The two raw files turned out to share heavily overlapping lineage; rescued 11,286 "Other"-bucketed roles with a tested keyword classifier |
| 01 | `01_eda_and_hypothesis_testing.ipynb` | Statistical EDA - ANOVA, chi-square, Welch's t-test, correlation | Remote-vs-onsite pay is not statistically significant pooled (p=0.146) - flips sign by role |
| 02 | `02_star_schema_construction.ipynb` | Building the 9-dimension + 1-fact star schema, proven live in SQLite | An index-vs-no-index experiment showed no real speedup (0.94x) at this data size - reported as measured, not assumed |
| 03 | `03_sql_analytics_layer.ipynb` | Real SQL: window functions, recursive CTE forecast, a manual median cross-checked against pandas | Window function beat an equivalent correlated subquery, verified identical results before trusting the speedup |
| 04 | `04_feature_engineering.ipynb` | Building the 40-column feature store - salary bands, skill-tag proxies, cost-of-living index, composite scores | Fixed a real gap found in Notebook 02 (46 unmapped country codes) and measured the improvement |
| 05 | `05_machine_learning_models.ipynb` | Regression (3 feature sets compared), classification (class-imbalance experiment), recommendation engine | R² went from 0.465 to 0.484 with leakage-safe title encoding; class-balancing improved minority recall but lowered macro-F1, reported either way |
| 06 | `06_segmentation_anomaly_and_explainability.ipynb` | KMeans employee segmentation, Isolation Forest anomaly detection, real SHAP explainability | k=4 personas picked by silhouette score, not a guess; Isolation Forest found 682 rows a plain percentile check would have missed entirely |

## Reading order

00 → 01 → 02 → 03 → 04 → 05 → 06. Each notebook ends with a "Next Step" (or
"Reflection", for notebook 06) section that says exactly what the following
notebook picks up, so the flow between them is explicit instead of
something you have to guess at.

## How these were built

Each notebook has a matching `build_notebook*.py` script in this same folder
(`build_notebook_00.py` builds notebook 00, `build_notebook.py` builds
notebook 01, and so on). I went this route instead of writing raw `.ipynb`
JSON by hand or working purely inside a live Jupyter session, because it
means the whole notebook - code, real captured output, and every chart - can
be rebuilt from scratch with one command any time the underlying data
changes, instead of me manually re-running cells and hoping I didn't miss
one. The scripts actually run every cell and capture the real stdout
and matplotlib output into the notebook, nothing in here is hand-typed or
faked.

```bash
python notebooks/build_notebook_00.py
python notebooks/build_notebook.py       # notebook 01 (EDA)
python notebooks/build_notebook_02.py
python notebooks/build_notebook_03.py
python notebooks/build_notebook_04.py
python notebooks/build_notebook_05.py
python notebooks/build_notebook_06.py
```

If you'd rather work interactively, once you `pip install -r
requirements.txt` you can open any of these `.py` files' cells directly in a
real Jupyter session - the logic is the same either way.

## Validation status

All 7 notebooks ran with zero execution errors, and I cross-checked the
numbers against each other and against the project's canonical pipeline
output (`docs/`, `ml/reports/`) before considering them done. I did catch and
fix two real bugs while building these (a stray-quote syntax error and a
recursive-CTE column reference error in Notebook 03) - both tested in
isolation before I re-ran the build, not left sitting in the shipped files.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
