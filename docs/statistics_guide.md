# Statistics Guide

This explains every number in `src/analysis/statistics_report.py` and the
Statistics tab of the Streamlit app, in plain language. Run the script
yourself first if you want to follow along with fresh numbers:

```bash
python src/analysis/statistics_report.py
```

It writes `data/quality_reports/statistics_report.json`, which both the
Streamlit app and this guide pull their numbers from.

## 1. Distribution shape - skewness and kurtosis

Skewness tells you if the data leans to one side. A skewness above about
0.3 means a right-leaning tail - a small number of very high earners
dragging the average upward, while most people sit below it. That's
exactly the shape salary data almost always has, and it's why the SQL and
ML layers lean on the median instead of the average everywhere.

Kurtosis tells you how "thick" the tails are compared to a normal bell
curve - are extreme values more or less common than a bell curve would
predict.

## 2. Normality test - why D'Agostino's K² instead of Shapiro-Wilk

Most statistics classes teach Shapiro-Wilk for checking if data follows a
normal bell curve. The problem is Shapiro-Wilk becomes unreliable, and
scipy actually caps it, well before 70,000 rows. D'Agostino's K² test
(built from skewness and kurtosis together) is the standard replacement
for large samples, so that's what this project uses.

The result: salary data does not follow a normal bell curve (p < 0.001, as
expected for almost any real-world dataset this size). This is the
statistical proof behind a decision made throughout the whole project -
using median and percentiles instead of assuming a normal distribution.

## 3. ANOVA - does a category actually affect salary?

ANOVA (Analysis of Variance) answers: "does splitting the data into groups
by this column explain a meaningful amount of the salary differences?" Two
are run here:

- **Role family** - yes, statistically significant (p < 0.001). Different
  roles pay differently, which matches what every SQL premium query shows.
- **Experience level** - also significant, and with an even bigger
  F-statistic than role family, meaning seniority explains more of the
  variation than which specific role you're in.

## 4. Welch's t-test - remote vs on-site pay

A t-test compares the average of two groups. Welch's version (used here)
doesn't assume both groups have equal variance, which matters because
remote and on-site pay don't necessarily spread out the same way.

Result: no statistically significant market-wide difference (p is well
above 0.05). More importantly, even ignoring the p-value, **Cohen's d**
(the effect size - how big the gap is in standard-deviation units) is
below 0.2, the usual cutoff for "small effect." So this isn't a borderline
call - remote and on-site pay about the same on average, market-wide. It
does flip in either direction depending on the specific role family - see
`sql/queries/04_salary_premium_analysis.sql`.

**Why effect size matters, not just the p-value**: with 70,000+ rows, even
a tiny, meaningless difference can come out "statistically significant"
just because the sample is huge. Cohen's d answers a different question -
not "is there technically a difference" but "is the difference big enough
to matter in real life."

## 5. Levene's test - is the spread equal, not just the average?

A t-test only compares averages. Levene's test checks something different:
is one group's pay more spread out (less predictable) than the other's,
even if the averages are close? Both tests are needed because two groups
can have the exact same average salary while one is far more volatile than
the other.

## 6. Chi-square - are two categories related?

Chi-square checks if two categorical columns are statistically associated
- here, experience level and remote-work status. The result shows they ARE
associated (p < 0.001), but **Cramér's V** (the effect size for chi-square)
shows the association is weak-to-moderate in practical terms. Statistically
real, but not something you'd want to build a strong prediction on by
itself.

## 7. Confidence intervals

A 95% confidence interval is the range where the TRUE average (if you
could observe every data job in the world, not just this sample) most
likely falls. Narrower ranges mean more reliable estimates, usually
because that group has more observations backing it up. This is why small
role families in the SQL layer often get filtered out with a minimum
sample size (`HAVING COUNT(*) >= 15` or similar) - a confidence interval
built on 8 rows isn't trustworthy enough to act on.

## 8. Correlation analysis

- **Seniority vs. salary** - Pearson correlation (used because the
  relationship is linear-ish): a solid positive relationship, which is a
  good sanity check that the data behaves the way you'd expect.
- **Cost-of-living index vs. salary** - Spearman correlation (rank-based,
  used because this relationship isn't perfectly linear): higher
  cost-of-living countries do tend to pay more in nominal dollar terms, but
  it's not a straight line.

## 9. Outlier analysis - three different definitions

There isn't one single correct definition of "outlier," so this project
uses three, each answering a different question:

1. **The ETL's 1st/99th percentile flag** (`is_salary_outlier` in the
   warehouse) - the simplest rule, applied once at load time.
2. **The IQR (interquartile range) rule** - the classic
   Q1 - 1.5×IQR / Q3 + 1.5×IQR bounds, computed fresh in this script and
   again in SQL file `11_market_benchmarking_advanced.sql`.
3. **Isolation Forest** (`ml/05_anomaly_detection.py`) - looks at several
   features together, not just the salary number alone, so it catches
   combinations that look wrong even when no single number is extreme.

They don't have to agree, and they don't - that's expected, since they're
answering genuinely different questions about what "unusual" means.

## Where these numbers show up elsewhere

- The Streamlit app's Statistics tab renders every result above with the
  same plain-language sentences.
- `docs/business_case_study.md` and the main `README.md` quote a few of
  the headline results (the ANOVA and t-test findings especially) for
  resume-bullet and interview use.
- `docs/interview_questions.md` has rehearsed spoken answers for "walk me
  through your statistical analysis."

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
