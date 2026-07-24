# Interview Questions & Answers

Grouped by phase. I wrote the answers the way I'd actually say them out
loud in an interview - real numbers, no vague hand-waving.

## Data Engineering / ETL (Phase 1)

**Q: Why two raw sources, and why didn't you just combine them?**
A: `salaries_clean.csv` overlaps heavily with the same underlying lineage as
part of `fact_salary_unified.csv`. Naively unioning them would double-count
a large chunk of the same observations. I kept `fact_salary_unified.csv` as
the canonical fact table and used `salaries_clean.csv` as an independent
validation/benchmark set instead.

**Q: How do you handle missing data?**
A: Every null is handled differently based on what it actually means. 142
missing `work_year` values got imputed with the dataset mode because
dropping them would have biased out the India/Naukri subset. 92 missing
`experience_level` values were left as genuine NULLs (not imputed, not
faked) and the fact table's `experience_key` foreign key is nullable to
match - I explicitly rejected the usual "always use an Unknown member"
convention here because it would hide a real data gap.

**Q: How do you handle outliers?**
A: Flagged, never deleted. `is_salary_outlier` marks anything outside the
1st-99th percentile, and every downstream query/model defaults to excluding
them but the raw data stays intact and auditable.

## Data Warehousing / SQL (Phase 2-3)

**Q: Why a star schema instead of one big flat table?**
A: Two reasons: query performance (narrow fact table with integer FKs,
small indexed dimensions) and BI tool fit - Power BI's VertiPaq engine is
built around star schemas, and a flat table would force every DAX measure
to aggregate over wide text columns instead of compressed integer keys.

**Q: Walk me through a window function you used.**
A: Pick 2-3 from `sql/queries/03_trends_yoy_and_moving_average.sql` and
`sql/queries/07_career_progression_and_forecasting.sql` and practice
explaining the recursive CTE forecast (Q69) specifically, since it's the
most advanced piece and the one most likely to get a follow-up question.

**Q: What's the recursive CTE actually doing?**
A: It projects salary forward 3 years using the trailing compound growth
rate observed in the historical data, recursively feeding each year's
projected value as the base for the next year's projection - the same
pattern used for compound interest schedules, applied here to avoid
hardcoding a fixed multi-year formula.

## Statistics (Phase 4)

**Q: What did your hypothesis testing actually show?**
A: ANOVA confirmed role family and experience level are both significant
salary drivers (p<0.001) - expected, but tested rather than assumed. The
more interesting result: a pooled Welch's t-test on remote vs. on-site pay
came back **not significant** (p=0.146) - I'd initially assumed remote
would pay more, ran the test, and reported what actually happened instead
of the assumption. It turns out the effect flips sign by role family and
washes out when pooled.

**Q: Why log-transform the salary target?**
A: Skewness of 0.447 measured directly in the EDA - right-skewed
distributions violate the linear-model assumption of normally distributed
residuals, and inverting predictions back with `expm1` keeps evaluation
metrics interpretable in real dollars rather than log-dollars.

## Machine Learning (Phase 6)

**Q: Your R² is only ~0.46. Is that a problem?**
A: It's an honest, moderate result, not a failure. Over half the salary
variance isn't explained by role/geography/experience/company/remote status
alone - because the data has no true skills, negotiation, or tenure
information, blends self-reported and posted-range salaries from multiple
scraped sources, and spans 94 countries' worth of currency variance. I'd
rather report 0.46 accurately than cherry-pick a metric that looks better.

**Q: How did you check for data leakage?**
A: I trained the same models on two feature sets - one with only "raw"
independent inputs, one adding Phase 5's aggregate features that are
themselves derived from the target salary. Best raw R²=0.465 vs. best
engineered R²=0.466 - a 0.002 gap, meaning the leakage risk is real in
principle but negligible in practice here. I still ship the `raw` feature
set as the one that gets tuned and saved, since it's the safer choice for
scoring brand new observations.

**Q: Why RandomForest/HistGradientBoosting over XGBoost/LightGBM?**
A: I built this without xgboost/lightgbm installed, so I used
sklearn's HistGradientBoostingRegressor, which is algorithmically very
similar (histogram-based gradient boosting). The code auto-detects
xgboost/lightgbm if installed and adds them to the comparison automatically
- no code changes needed on a machine that has them.

**Q: Your classification accuracy is 38.8%. Isn't that bad?**
A: For 7 classes with real imbalance, exact-match accuracy is the wrong
headline number. 75% of predictions land within one adjacent salary band -
the model rarely confuses a sub-$50K earner for a $300K+ earner. I lead
with that number because it's the actually meaningful one for a "which
bracket am I probably in" feature.

**Q: Why didn't you use collaborative filtering for the recommendation
engine?**
A: There's no user-item interaction data in this dataset - no clicks, no
applications, no saves. Collaborative filtering needs behavioral data that
doesn't exist here, so I built a transparent, explainable content-based
recommender instead, directly on the validated salary-premium statistics.
That's a legitimate design choice for this data, not a fallback I'm
embarrassed about.

## Feature Engineering (Phase 5)

**Q: You don't have a real skills column - how did you handle "skill
premium"?**
A: I mined keyword tags directly from job titles (e.g. a title containing
"cloud" gets `has_cloud=1`) and I say explicitly, in the code and the docs,
that this is a title-mined proxy, not a real skills taxonomy. I also caught
a small-sample problem myself - `has_bigdata` showed a -73% "premium" on
only 146 observations - and added a reliability filter (n≥100) before
letting any tag's premium feed into the composite score.

**Q: Your cost-of-living index - where's that from?**
A: It's an explicitly documented placeholder constant (US=100 baseline),
not a licensed API - I say so directly in the module's docstring and the
feature dictionary. The pipeline is structured so swapping in a real
licensed COL API (Numbeo/Mercer/ECA) later is a drop-in change; every
downstream feature that uses it keeps working unchanged.

## General / Project Management

**Q: What would you do differently with more time?**
A: Three things: (1) proper K-fold target encoding for the aggregate ML
features instead of the simpler full-dataset aggregation used here, to
close even the small leakage gap; (2) `class_weight="balanced"` or SMOTE
for the severely imbalanced `300K+` salary band; (3) a live Adzuna API
integration instead of static CSV snapshots, so the "current" market data
stays current.

**Q: What was the hardest data quality issue you found?**
A: While testing the recommendation engine on India data, I got
implausibly low salary medians (~$17-23K for a Senior Data Scientist) and
almost assumed it was a currency conversion bug. I checked instead -
computed the implied INR/USD rate across 6,496 rows and found a consistent,
correct 86.5 rate. It wasn't a bug; India data-role pay really is that
much lower in nominal USD terms. The lesson I'd tell an interviewer: always
verify a suspicious number before "fixing" it - sometimes the surprising
number is just the real world.

## Advanced SQL (the 09-11 files, 125 queries total)

**Q: How do you build a pivot table in Postgres? It doesn't have PIVOT.**
A: `FILTER (WHERE ...)` inside each aggregate function, one column per
value you want pivoted out. For example, role_family down the rows and
experience_level across the columns: `AVG(salary_usd) FILTER (WHERE
experience_level = 'Senior')` as one column, repeated for each level. It's
the standard Postgres pattern - see `sql/queries/09_salary_bands_pivoting_cohorts.sql`
Q84-Q86 for three different pivot examples.

**Q: Walk me through a cohort analysis you wrote.**
A: Q88 groups every role_family by the earliest year it appears in the
data (its "cohort year"), then tracks that role family's median salary in
every following year, labeled by years-since-cohort-start. It's the same
structure as a customer-retention cohort table, just applied to salary
data instead of customer behavior.

**Q: How would you find a statistical outlier using pure SQL, no ML?**
A: Two ways, both in `sql/queries/11_market_benchmarking_advanced.sql`: a
z-score (Q113, flags anything more than ~3 standard deviations from its
role family's mean) and the IQR rule (Q114-Q115, Q1 minus 1.5×IQR to Q3
plus 1.5×IQR). I computed both and cross-checked the count each one flags
against the ETL's own simpler percentile-based flag, since none of the
three definitions is uniquely "correct."

**Q: What's a self-join actually good for?**
A: Comparing every row in a table against every other row in the same
table. Q110 uses one to build an all-pairs comparison of company sizes -
median salary of Small vs Medium, Small vs Large, Medium vs Large, all in
one result set, without hardcoding each pair by hand.

## Employee Segmentation (unsupervised ML)

**Q: How did you pick the number of clusters?**
A: I didn't pick it upfront - I tried k=3 through k=7, measured silhouette
score for each one, and kept whichever scored best (k=4, silhouette
0.366). That makes the choice something I can defend with a number, not a
guess I made because 4 or 5 "felt right."

**Q: Why KMeans instead of DBSCAN or hierarchical clustering?**
A: Speed and interpretability. KMeans runs fast enough on 70,000+ rows,
and its cluster centers translate directly into a plain-language persona
("High-Pay Senior Remote-First") that an HR audience can actually use.
DBSCAN and hierarchical clustering can find more exotic cluster shapes,
but that flexibility matters less here than being able to explain each
group in one sentence.

**Q: How do you know the clusters are actually meaningful, not just
mathematical artifacts?**
A: One of the four personas came out almost entirely India-based, with a
much lower cost-of-living index and salary than the others - and that
exact pattern is already independently visible in the SQL geographic
queries and the country-level statistics. Two completely different
techniques (SQL aggregation and unsupervised clustering) landing on the
same real-world grouping is a form of validation neither one gets on its
own.

## Anomaly Detection

**Q: How is this different from the outlier flag you already had in the
ETL layer?**
A: The ETL flag (`is_salary_outlier`) only looks at salary_usd on its own
- anything outside the 1st-99th percentile. Isolation Forest looks at
several features together (salary, seniority, remote status, company
size, cost-of-living index). A $180,000 salary isn't extreme on its own,
but a $180,000 Entry-level fully-remote salary in a low-cost-of-living
country is an unusual combination - only the multivariate method catches
that.

**Q: What did comparing the two methods actually show?**
A: Real, measured numbers - 33 rows both methods agreed were unusual (the
highest-confidence data-quality candidates), 682 rows only Isolation
Forest caught (combinations that look wrong together but not on their
own), and 1,406 rows only the ETL's percentile rule caught (genuinely high
earners who are extreme in dollar terms but a normal combination of
features otherwise, like a very senior person at a very large company).
That split is the actual insight - neither method alone tells the full
story.

**Q: Why contamination=0.01 specifically?**
A: I matched it to the ETL's own 1st/99th percentile flag on purpose, so
the two methods' flag counts are directly comparable instead of one
method flagging 1% of rows and the other flagging 5% for no principled
reason.

## SHAP Explainability

**Q: You already had permutation importance. Why add SHAP on top?**
A: They answer different questions. Permutation importance asks "how much
does the model get worse if I shuffle this feature?" - a global,
model-agnostic number. SHAP asks "for this ONE prediction, how many
dollars did each feature push it up or down?" - both global and per-row,
and exact for tree models via `shap.TreeExplainer`. Permutation importance
can't give you a single-row explanation; SHAP can. I kept both because
each does something the other can't.

**Q: What did SHAP actually show you?**
A: The same top drivers permutation importance and the SQL premium queries
already pointed to - the target-encoded job title, seniority rank, the
cost-of-living index, and the North America region. Three independent
methods agreeing is a much stronger signal than any single one of them
would be alone. SHAP also let me build one fully worked example showing a
prediction broken down dollar-by-dollar from the model's baseline - that's
the exact "why did I get this number" explanation a real product needs,
and permutation importance alone can't produce it.

## Business Insights (docs/business_insights.md)

**Q: How did you turn a technical project into 100 business insights?**
A: Every insight is pulled from a real number already computed somewhere
else in the project - a SQL query result, a statistics test, or a model
metric - and reframed as "what happened, why it matters, what to do about
it." I organized them into 13 categories (Executive, HR, Recruitment,
Salary, Skills, Career, Industry, Country, Remote Work, Experience,
Education, Market Trends, Recommendations) so someone can jump straight to
the category relevant to their question instead of reading 100 in order.

**Q: Give me one insight where you flagged your own data as misleading.**
A: The Skills category has an insight about "Cloud" and "Big Data"
keyword tags showing a NEGATIVE salary premium in this dataset. That's not
a real finding - it's a confound, because those tags correlate with lower-
paying regions and more junior roles in this specific sample. I wrote that
insight specifically to warn against the wrong conclusion, not to report a
misleading number as if it were true. Being able to catch and flag your
own data's confound is a stronger signal in an interview than pretending
every number is clean.

**Q: What's an insight you flagged as a genuine open question, not a
confident finding?**
A: Median salary rose steadily from 2020 through 2023 then eased back in
2024-2025. I don't know if that's a real market cooling, a shift in which
countries and roles got more heavily represented in later years, or both
- and I said so directly instead of picking a confident-sounding
explanation just to have one.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com

## Real database validation and the bugs it caught

**Q: You say you validated this against a real database. What does that
actually mean?**
A: I didn't just write the SQL and assume it worked - I stood up a real
PostgreSQL 16 instance, loaded the full 71,531-row dataset through the
actual loader script, and ran all 125 queries against it end to end.
That process found 5 real bugs. Full write-up with the actual fix for
each one is in `docs/how_to_run.md`.

**Q: Walk me through the search_path bug specifically.**
A: The DDL files each start with `SET search_path TO salary_dw;`, which
only affects the session that ran the DDL. A brand new connection -
a fresh psql session, Power BI, or the app's own database connection -
defaults back to Postgres's standard `public` search path. So a stored
procedure or function whose body references an unqualified table name
like `vw_salary_enriched` works fine when you create it, then fails the
moment anyone else connects and calls it. The real fix, not a workaround,
is pinning `SET search_path = salary_dw, public` directly on the function
or procedure definition itself - that's the documented Postgres pattern
for exactly this situation, and it works regardless of who's calling it.

**Q: Tell me about the self-join bug. How did you even catch it?**
A: I had a query joining a view to itself to compare every pair of role
families, with my own comment claiming it was "144 rows, fine at this
scale." That comment was checking the number of role-family PAIRS, not
the actual join cardinality - the join ran against the raw 70,092-row
table, so before GROUP BY could reduce anything, Postgres was building
the full cross product of every row in one role family against every row
in another. I caught it because the query just sat there instead of
returning, so I checked `pg_stat_activity` and saw it still marked
"active" after several minutes. The fix was aggregating each role family
down to one row in a CTE first, then joining that 12-row result to
itself - same logical answer, and it now runs in about a second.

**Q: Why does this story matter more than just saying "the queries work"?**
A: Because "the queries work" is a claim, and running them against a real
database with real data is the actual test of that claim. Two of these
five bugs (the search_path issue and the self-join) would have looked
completely fine in a code review and only shown up the moment someone
actually ran the project the way a real user would. Finding and fixing
them - and writing down what actually went wrong - says more about how I
work than if I'd never hit a bug at all.
