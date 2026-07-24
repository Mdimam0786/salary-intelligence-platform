# Business Case Study

*This is the story version - the one I'd actually say out loud in an
interview, not the spec version.*

## The problem I started with

Two messy, overlapping salary files (149K raw rows combined), no shared
column structure between them, no data dictionary, and no way to tell if a
row was someone's real paycheck or just a number scraped off a job ad. As
they were, neither file could actually answer "what should this role pay?"
- especially for India, which most public salary tools barely cover at all.

## How I approached it

I didn't want to just clean the CSV and throw together a chart. I built it
in phases, the way I'd expect a real data team to: reconcile the two
sources → build a warehouse → write the analytics → validate the insights
with real stats → engineer features → train models → build the BI report →
write it all up → deploy it. Each phase produces something the next phase
can actually trust, instead of re-deriving the same numbers a different way
every time.

## What I actually found along the way (this is the part worth telling)

- **6,215 duplicate rows** were hiding in a dataset that looked clean at
  first glance - I only found them by checking a proper business key, not
  just running `.duplicated()` on the whole row.
- **11,286 job titles** had been dumped into a generic "Other" bucket - I
  wrote a rule-based classifier to fix that instead of just leaving it as
  noise.
- I assumed remote roles would pay more. They don't, not overall (Welch's
  t-test, p=0.146) - it flips sign depending on the role family and
  cancels out once you pool everything. I reported what the data actually
  showed, not what I expected going in.
- A "-73% big data skill premium" number turned out to be a statistical
  fluke from only 146 rows, not a real signal. I caught it with a
  sample-size check before it ended up on a dashboard telling someone the
  wrong thing.
- India's salary medians came out around $17-23K for senior roles, which
  looked like a currency conversion bug at first. It wasn't - I checked
  the INR/USD rate across 6,496 rows and it held steady at 86.5, so the
  number was real.
- A regression model was quietly leaking its own target through some
  engineered features, which would've made it look better than it should.
  I measured the actual leakage (0.002 R², basically nothing) instead of
  just ignoring the risk or throwing out the features altogether.

## What came out of it

A pipeline that goes raw data → PostgreSQL star schema → 125 SQL queries →
statistically validated EDA → a 40-feature ML-ready store → salary
prediction + classification + recommendation models → a 17-page BI report →
a public demo. Every number that ends up on a dashboard or inside a model
has a real, checkable answer behind it for "how sure are you about this."

## The one-liner for a resume

*"Built an end-to-end salary intelligence platform on 71K+ real job
postings - PostgreSQL star schema, 125 analytical SQL queries, validated ML
models (salary prediction + classification + recommendation), and a 17-page
BI suite - with every data-quality tradeoff and model limitation actually
tested and written down, not assumed."*

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
