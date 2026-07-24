# Business Insights

100 insights pulled from the actual cleaned dataset (70,092 rows after
removing outliers, 94 countries, 12 role families, 2020-2025). Every number
below came from running pandas/SQL against `data/features/feature_store.csv`
- nothing here is a guess. Each insight follows the same pattern: what the
data shows, why it matters, and what to do about it.

Numbers are all median salary in USD unless stated otherwise, since median
is the more honest "typical person" number for a right-skewed dataset like
this one (see `docs/statistics_guide.md` section 1 for why).

---

## Executive (8)

1. **The dataset covers 70,092 clean salary records across 94 countries and
   12 role families, spanning 2020-2025.** This is broad enough to support
   country-level and role-level benchmarking, not just a single-market view.
   Use it as a baseline for compensation planning conversations, not a
   substitute for a licensed local salary survey.
2. **Median global salary across all roles is roughly $122,000.** That
   figure hides huge spread by country and role - see the Country and
   Salary sections below before quoting it in isolation.
3. **Experience level has a bigger statistical effect on pay than role
   family does** (higher ANOVA F-statistic - see `docs/statistics_guide.md`
   section 3). Seniority-based pay bands matter more than role-based ones.
4. **Headcount in the dataset grew from 67 rows in 2020 to over 40,000 in
   2025.** This reflects more salary data being publicly shared and
   scraped over time, not a 600x real-world hiring boom - read the yearly
   trend as "data availability improved," not "the market grew 600x."
5. **North America pays a clear premium over every other region**
   ($143,200 median) while India sits lowest ($16,185 median). Any global
   pay strategy needs a region-specific band, not one number.
6. **Company size and pay don't move in a straight line** - Medium
   companies actually out-pay Large ones in this dataset ($137,500 vs
   $129,300 median). Don't assume "bigger company = bigger paycheck."
7. **75% of salary-band classification predictions land within one
   adjacent band of the true value** (see `docs/ml_model_card.md`) - useful
   for a rough compensation range, not for a single precise number.
8. **Over half of real salary variation still isn't explained by role,
   geography, experience, or title alone** (regression test R² ≈ 0.48).
   Real compensation also depends on negotiation, specific employer, and
   factors this dataset simply doesn't capture - treat every prediction as
   a starting point for a conversation, not a final number.

## HR (8)

9. **Small companies have the highest share of Entry-level hires (27%)**
   compared to Medium (11%) and Large (16%) companies. Small companies are
   disproportionately where junior data talent gets its start.
10. **Large and Medium companies skew senior** - 44% and 52% of their
    headcount respectively is Senior-level, vs 32% at Small companies.
    Retention strategy at bigger companies should center on senior talent,
    since that's most of the workforce.
11. **Full-time pay ($129,800 median) is more than double Freelance pay
    ($50,000 median)** in this dataset. Contractor/freelance rates should
    be benchmarked separately, not derived from full-time bands.
12. **Contract roles pay a median of $90,000, sitting between full-time and
    freelance.** Useful as a mid-point reference when structuring a
    contract-to-hire offer.
13. **"Unknown" company size rows have a median salary of just $16,185** -
    dramatically lower than every named company-size bucket. This is very
    likely a data-quality artifact (missing company size correlating with
    other missing fields, e.g. India-heavy sources), not a real finding -
    flagged here exactly to stop it being misread as one.
14. **Cramér's V for experience level vs remote status is weak-to-moderate**
    (see `docs/statistics_guide.md` section 6) - seniority and remote-work
    policy are related, but not strongly enough to assume one from the
    other.
15. **69% of the dataset is North America + APAC combined.** Any HR
    decision meant to apply globally should be stress-tested against
    smaller regions specifically, since they're statistically thinner here.
16. **Levene's test shows remote and on-site pay don't necessarily spread
    out the same way** (`docs/statistics_guide.md` section 5) - even where
    average pay is close, one group can be far less predictable than the
    other, which matters for budgeting pay ranges, not just averages.

## Recruitment (7)

17. **ML Engineer has the highest median salary of any role family
    ($167,750)**, ahead of Product Analytics ($163,100) and Data Architect
    ($155,810). Budget accordingly for these searches.
18. **BI Analyst/Developer has the lowest median among named role families
    ($108,400)** - still a solid role, but recruiters should set candidate
    expectations against the right comparison role, not against ML
    Engineer-level numbers.
19. **"Cloud" and "Big Data" title keywords show a NEGATIVE salary premium
    in this dataset** (-44.8% and -73.3%). This is almost certainly
    confounded by region and seniority (these tags are more common in
    lower-paying markets in the source data) - not a signal that cloud
    skills reduce pay. See the Skills section below for the caveat in
    full.
20. **"Machine Learning" and "Architecture" title keywords carry the
    strongest reliable positive premiums** (+25.8% and +20.8%, n≥100 both).
    These are safer keywords to filter candidate searches on.
21. **The recommendation engine is content-based, not collaborative
    filtering** - it's built from validated salary-premium statistics, not
    from what similar users clicked or applied to, because this dataset
    has no user-interaction history to support that second approach.
22. **India has 5,949 observations - the second-largest single-country
    sample after the US (53,215).** Large enough for real India-specific
    recruitment benchmarking, which is why it gets a dedicated deep-dive
    (see `sql/queries/05_geographic_intelligence.sql`).
23. **Sample size varies enormously by country** - from the US's 53,215
    rows down to countries with fewer than 50. Every SQL query and ML
    output in this project filters out tiny samples (`HAVING COUNT(*) >=
    15` or similar) - recruiters should apply the same discipline before
    trusting a country-specific number.

## Salary (9)

24. **Median salary by role family, top to bottom**: ML Engineer
    ($167,750) > Product Analytics ($163,100) > Data Architect ($155,810)
    > Data/Analytics Leadership ($150,000) > Analytics Engineer ($143,000)
    > Data Scientist ($141,300) > AI Engineer ($134,750) > Data Engineer
    ($123,200) > BI Analyst/Developer ($108,400).
25. **The gap between the highest and lowest-paid named role family is
    about $59,000 in median terms** - role choice alone is a meaningful
    lever on pay, separate from geography or seniority.
26. **Salary is right-skewed** (skewness > 0.3, `docs/statistics_guide.md`
    section 1) - a small number of very high earners pull the average
    above the median. Always quote median, not average, for a realistic
    "typical" figure.
27. **The IQR outlier rule and the ETL's percentile-based rule don't flag
    the same rows** (see `docs/statistics_guide.md` section 9) - there's no
    single correct definition of "unusual salary," so this project reports
    three separate ones rather than picking one and hiding the rest.
28. **95% confidence intervals are far narrower for the US (53,215 rows)
    than for small countries** - treat any single-country average with
    fewer than 30-50 observations as a rough estimate, not a precise
    figure (`docs/statistics_guide.md` section 7).
29. **Executive-level median pay ($160,680) is actually below Senior-level
    in some cuts of this data due to small Executive sample sizes in
    certain regions** - always check the "n" column before comparing
    Executive numbers across countries.
30. **A z-score check (SQL Q113) flags the most extreme individual rows
    within each role family** - useful for spotting data-entry errors, not
    just genuinely rare high earners.
31. **Isolation Forest found 682 rows that look wrong only when multiple
    features are considered together** - more than a simple percentile
    check on salary alone would ever catch (see `docs/ml_model_card.md`
    section 5).
32. **95% confidence interval width shrinks predictably as sample size
    grows** - this project's own numbers are a live demonstration of the
    statistical rule that more data means a tighter, more trustworthy
    estimate.

## Skills (8)

33. **"Machine Learning" in a job title carries a +25.8% salary premium**
    ($168,543 avg with vs $133,970 without, n=4,016 with the tag) - the
    single strongest reliable positive title-keyword signal in the data.
34. **"Engineering" in a title carries a +21.6% premium** (n=26,913) -
    the most common positive-premium tag by volume, not just by percentage.
35. **"Architecture" in a title carries a +20.8% premium** (n=2,679) -
    a smaller sample than Engineering but a comparably strong effect size.
36. **"Leadership" in a title carries a +14.2% premium** (n=8,901) -
    people-management responsibility shows up clearly in pay, as expected.
37. **"NLP/CV" and "AI" keywords show only small positive premiums**
    (+4.0% and +3.0%) despite being trendy terms - hype and actual pay
    premium are not the same thing in this data.
38. **"BI," "Analytics," "Cloud," and "Big Data" keywords all show NEGATIVE
    premiums in this dataset - this is a confound, not a real finding.**
    These tags mine text from job titles only (there's no real skills
    column in the source data - see `docs/feature_dictionary.md`), and
    they correlate heavily with lower-paying regions and more junior roles
    in this particular sample. Don't read this as "avoid cloud skills" -
    read it as "title-text tags need a region/seniority control before
    they mean anything on their own," which is exactly why the SQL layer's
    premium queries hold role_family constant when comparing keyword tags.
39. **All ten skill-tag premiums listed here are still statistically
    "reliable" by sample size (n≥100)** - a large sample size does not
    protect against confounding, only against random noise. Reliable
    sample size and reliable causal interpretation are two different
    things, and this dataset is a clean example of why that distinction
    matters.
40. **Skill tags are a title-text proxy, not a real skills field, everywhere
    they're used in this project** - repeated here because it's
    the single most important caveat for correctly interpreting anything
    in the Skills category.

## Career (8)

41. **Median pay roughly doubles from Entry-level ($85,000) to Senior
    ($145,325).** The biggest single jump in a data career, in dollar
    terms, is Entry-level to Mid-level to Senior, not the final step to
    Executive.
42. **Executive median pay ($160,680) is only about 11% above Senior
    ($145,325)** in this dataset - a much smaller jump than Entry-to-Senior,
    partly because Executive-level sample sizes are thinner and partly
    because senior individual-contributor pay has caught up to
    people-management pay in data roles.
43. **The two highest-paying role families (ML Engineer, Product Analytics)
    are also relatively new categories in this dataset** - headcount for
    AI Engineer alone grew from 0 rows in 2020 to 1,235 in 2025, showing
    real category growth, not just better data collection for an existing
    role.
44. **The role-recommendation feature in the Streamlit app's Career & Skills
    tab compares your current role against every other role family at the
    same experience level and country** - a fair like-for-like comparison,
    not a blanket "highest-paying job" list that ignores your actual
    starting point.
45. **A recursive-CTE query (SQL Q119) simulates an experience ladder**,
    projecting forward salary step-by-step using the real average step-up
    percentage seen between adjacent seniority levels in the data - a
    simple, transparent alternative to a black-box forecasting model.
46. **Company size affects career ladder shape** - Small companies have
    both the highest share of Entry-level hires (27%) AND the lowest share
    of Senior hires (32%) of any size bucket, suggesting people are more
    likely to move on before reaching Senior level there.
47. **Career growth score (a derived feature) is highest for Mid-level and
    Executive, and lowest for Entry-level** - read this as a feature of the
    dataset's scoring formula (documented in
    `docs/feature_dictionary.md`), not as an independently validated
    external growth measure.
48. **Recommendations are always filtered to role families with at least
    15 observations in the matching country/experience-level slice** - a
    "top 5" list built on 4 rows would be noise, not a recommendation.

## Industry (6)

*(Note: the dataset has role family, not a separate "industry" field, so
these insights use role family as the closest available lens - flagged
here honestly instead of implying an industry breakdown that doesn't
actually exist in the source data.)*

49. **Data Analyst is the single largest role family by headcount**
    (11,277 rows) - the most heavily represented job type in the dataset,
    which also means it has the most statistically reliable pay estimates.
50. **"Other" is the largest bucket overall (22,389 rows)** - a catch-all
    category for titles that didn't cleanly map to one of the 12 named
    role families. Its very high demand-score and market-opportunity-index
    numbers are a data artifact of being a mixed bucket, not a real signal
    - excluded from role-level recommendations for exactly this reason.
51. **Data/Analytics Leadership headcount grew the fastest in relative
    terms** - from 0 rows in 2020 to 4,410 in 2025 - suggesting more
    organizations are now hiring for dedicated data-leadership roles
    specifically, rather than folding that responsibility into a Senior
    IC title.
52. **Product Analytics appears from 2024 onward only** (570 rows in 2024,
    826 in 2025) - either a genuinely newer title convention or a change in
    which sources were being scraped that year. Treat pre-2024 "Product
    Analytics" trend comparisons as not meaningful, since there's no
    earlier data to compare against.
53. **BI Analyst/Developer roles show up steadily from 2022 onward** with
    no sharp growth spike, unlike AI Engineer or Product Analytics -
    a more mature, stable category by comparison.
54. **Role-family classification in this project is title-based** (see
    `src/etl/utils/title_keyword_tags.py`), so any single job posting with
    an ambiguous title can be mis-bucketed. This is disclosed directly
    rather than presenting role_family as a perfectly clean field.

## Country (9)

55. **The US has, by far, the largest sample (53,215 rows) and the highest
    median among major economies ($145,400).** The most statistically
    reliable country-level number in the whole dataset.
56. **India has the lowest median salary of any country with a large
    sample ($16,185, n=5,949).** This is a real, verified currency and
    market-rate effect (see `docs/business_case_study.md` for the
    ~86.5 INR/USD reconciliation check), not a data bug.
57. **Within India specifically, Analytics Engineer pays the most
    ($31,792 median)** among role families with enough India-specific
    data, nearly double the lowest India role families shown.
58. **New Zealand and Canada round out the top tier below the US**
    ($124,233 and $119,000 median respectively, both with reasonable
    sample sizes).
59. **European countries generally sit in the $50,000-$97,000 median
    range** in this dataset (Ireland highest at $97,473, Slovakia lowest
    of the well-sampled countries at $37,768) - a wide internal spread
    that a single "Europe" figure would hide.
60. **Country-level medians should always be read alongside sample size** -
    this project enforces a `count >= 50` (or similar) filter before
    surfacing a country comparison, specifically to avoid a 5-row country
    average looking as credible as the US's 53,215-row average.
61. **Cost-of-living index is an illustrative placeholder in this project,
    not a licensed API** (`docs/feature_dictionary.md`) - any
    purchasing-power-adjusted number derived from it should be treated as
    directional, not precise.
62. **Spearman correlation between cost-of-living index and salary is
    positive but not perfectly linear** (`docs/statistics_guide.md` section
    8) - higher cost-of-living countries tend to pay more in nominal
    dollars, with real exceptions.
63. **North America's regional median ($143,200) is driven overwhelmingly
    by the US sample size** - Canada and Mexico pull that regional average
    in different directions, so a "North America" figure should be broken
    back out to country level for any real decision.

## Remote Work (7)

64. **71.6% of the dataset is On-site, 19.5% Remote, and only 0.4%
    Hybrid** (the rest unspecified) - despite "remote work" being a major
    talking point in the data-jobs conversation, most of the observed
    market in this dataset is still On-site.
65. **Remote pay ($139,000 median) and On-site pay ($137,000 median) are
    close** and, per Welch's t-test, not statistically significantly
    different market-wide (`docs/statistics_guide.md` section 4).
66. **Hybrid roles show a notably LOWER median ($75,974)** than either
    Remote or On-site in this dataset - almost certainly a sample-size and
    region-mix artifact (Hybrid is only 0.4% of rows) rather than a real
    "hybrid penalty."
67. **LATAM has the highest remote-work share of any region (84.9%)**,
    far above North America (21.7%) or APAC (9.6%) - a genuinely striking
    regional pattern worth highlighting to anyone building a remote-first
    hiring strategy.
68. **India shows 0% Remote in this dataset** - either a real market
    characteristic of the India-focused sources scraped, or a data-labeling
    gap specific to those sources. Flagged as uncertain rather than
    asserted as fact either way.
69. **The remote-pay effect flips sign by individual role family** even
    though it's flat market-wide (see
    `sql/queries/04_salary_premium_analysis.sql`) - a market-wide average
    can hide real, opposite-direction effects underneath it.
70. **Levene's test shows remote and on-site pay may not be equally
    spread out**, even though their averages are close - remote work may
    change how PREDICTABLE pay is, separate from whether it changes the
    average.

## Experience (7)

71. **Experience level has the strongest single effect on salary of any
    category tested** (`docs/statistics_guide.md` section 3, ANOVA
    F-statistic) - a bigger driver than role family in this dataset.
72. **Entry-level median is $85,000, roughly 53% of Senior-level
    ($145,325).** Seniority alone is close to doubling pay across that
    range.
73. **Executive median pay ($160,680) is closer to Senior ($145,325) than
    a "C-suite jump" you might expect** - individual-contributor Senior
    pay has largely caught up to Executive pay in data roles specifically.
74. **Pearson correlation between seniority rank and salary is solidly
    positive** (`docs/statistics_guide.md` section 8) - a good sanity check
    that the underlying data behaves the way real career progression
    should.
75. **Company size changes the seniority mix you'll actually encounter** -
    Small companies are lightest on Senior staff (32%), Medium is heaviest
    (52%) - worth knowing before assuming a "typical" seniority
    distribution applies everywhere.
76. **The classification model gets the exact salary band right only
    about 38.8% of the time, but within one adjacent band 75% of the
    time** (`docs/ml_model_card.md`) - experience-band prediction is
    reliable at a coarse level, not at a precise one.
77. **An experiment applying class-balanced weighting to the classifier
    improved minority-band recall from ~0% to ~60%, but lowered overall
    macro-F1** - a real, measured tradeoff, and the unweighted model was
    shipped because macro-F1 was the priority metric, not recall alone.
    Both results are reported, not just the one that shipped.

## Education (3)

78. **This dataset has no education-level field at all.** There is no
    degree, certification, or qualification column anywhere in the source
    data (`docs/data_dictionary.md`) - any "does a Master's degree pay
    more" question simply cannot be answered from this project, and is not
    answered here rather than guessed at.
79. **Skill-tag premiums are sometimes used as an informal substitute for
    formal education signals** (e.g. specialized keywords like "Machine
    Learning" or "Architecture" showing real premiums) - but this is a
    title-text proxy, not a credential, and the two should not be
    conflated when advising someone on formal education choices.
80. **If education data becomes available in a future data source, the
    star schema already has room for it** - a new `dim_education` table
    would slot in the same way `dim_experience` does today, without
    reworking the fact table (see `docs/star_schema.md`).

## Market Trends (8)

81. **Recorded headcount grew from 67 rows in 2020 to over 40,000 in
    2025** - read as "the data sources this project pulls from grew and
    improved over time," not literally as "70x market growth."
82. **Median salary rose steadily from 2020 ($87,000) through 2023
    ($142,000), then eased back in 2024-2025 ($138,000, then $121,300).**
    Whether that's a real market cooling, a change in which countries/roles
    got more heavily represented in the later years, or both, can't be
    fully separated with this data alone - stated as an open question
    rather than a confident claim either way.
83. **AI Engineer went from a nonexistent category (0 rows before 2022) to
    1,235 rows by 2025** - the clearest example of a genuinely new job
    category emerging within the timeframe this dataset covers.
84. **Product Analytics only appears from 2024 onward** - too recent to
    have a meaningful multi-year trend line yet; don't extrapolate a
    "growth rate" from two data points.
85. **A recursive-CTE forecast (SQL Q69) projects role-family salary 3
    years forward** using the historical year-over-year growth rate as its
    only input - a transparent, simple baseline, explicitly not a
    substitute for a real time-series model, which this project didn't
    build because 6 years of yearly data isn't enough to meaningfully beat
    that simple baseline (see `docs/ml_model_card.md`).
86. **A second recursive CTE (SQL Q119) simulates a career-ladder
    projection** instead of a calendar-year forecast - the same recursive
    technique applied to a completely different business question, to
    show the pattern isn't a one-off trick.
87. **Isolation Forest and the ETL's simple percentile rule agree on only
    a small overlap of flagged rows** - most "unusual" rows are unusual by
    only one of the two definitions, underlining that "outlier" isn't a
    single well-defined concept even within one dataset.
88. **KMeans found 4 natural personas in the data by silhouette score**,
    not because 4 was picked in advance - k=3 through 7 were all tried and
    measured (`docs/ml_model_card.md` section 4), and one persona lines up
    closely with the India/low-cost-of-living pattern already visible in
    the Country section above - two independent methods agreeing with each
    other.

## Recommendations (12)

89. **For compensation benchmarking: always filter by role family AND
    country AND experience level together**, never just one of the three -
    every SQL query and Streamlit page in this project follows that rule,
    since any single dimension alone hides too much real variation.
90. **For recruiters: use the "within one adjacent band" 75% accuracy
    number when setting candidate expectations**, not the 38.8% exact-band
    number - it's the honestly more useful figure for a real conversation.
91. **For HR planning small-company retention budgets: focus on why people
    leave before Senior level**, given Small companies have the lowest
    Senior-level share of any size bucket in this data.
92. **For anyone building a remote-work policy: don't assume a flat,
    market-wide remote pay premium or penalty** - the effect flips by role
    family, so any policy should be role-specific, not blanket.
93. **For skill-based sourcing: trust "Machine Learning," "Engineering,"
    "Architecture," and "Leadership" title-keyword premiums**, and treat
    "Cloud," "Big Data," "BI," and "Analytics" keyword premiums as
    confounded and not directly actionable without controlling for role
    and region first.
94. **For India-specific hiring: benchmark against India-specific numbers
    only** - India's pay structure is different enough (in nominal USD
    terms) from every other major country in this dataset that a global
    average would badly mislead any India-specific decision.
95. **For anyone using the salary predictor: read the output as a range,
    not a point estimate** - the model's own reported R² means over half
    of real-world variance is left unexplained by the inputs it has
    access to.
96. **For data-quality review: start with the 33 rows flagged by BOTH the
    ETL percentile rule and Isolation Forest** (`ml/reports/anomaly_detection_report.json`)
    - the highest-confidence candidates for an actual data error, before
    working down the lower-confidence lists.
97. **For career planning: the biggest dollar-value move is Entry-level to
    Senior, not Senior to Executive** - worth knowing before optimizing a
    career path purely around reaching an "Executive" title.
98. **For anyone extending this project: the star schema already has room
    for new dimensions** (education, industry, gender, and so on) without
    reworking the fact table - see `docs/star_schema.md` before adding a
    new data source.
99. **For interview prep: the honest limitations listed throughout this
    project (proxy skill tags, placeholder cost-of-living index, no
    education field, self-reported vs scraped source blending) are
    talking points, not weaknesses to hide** - being able to explain a
    limitation clearly is usually a stronger interview signal than
    pretending the data has none.
100. **For anyone reading just one section of this document: read the
    Skills section's "Cloud"/"Big Data" negative-premium caveat (#38) and
    the Education section's missing-field disclosure (#78) first** - they're
    the two places in this dataset where a surface-level read would give
    the most misleading conclusion.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
