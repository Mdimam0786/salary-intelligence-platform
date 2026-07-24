# Business Requirements Document (BRD)

## 1. The problem

If you ask "what should this role pay, in this country, at this experience
level?", most people don't have a good way to answer that. Job seekers,
recruiters, and hiring managers in data/analytics/ML roles usually end up
guessing, or trusting a random number from a salary site. Most of those
sites are US-focused, don't say whether the number is a real paid salary or
just a job-ad's posted range, and don't tell you how much to actually trust
the number.

## 2. Who this is for

| Who | What they want to know |
|---|---|
| Job seeker | "What's my market value, and what would raise it?" |
| Recruiter | "What should I offer this candidate?" |
| Hiring manager | "Are we paying fairly for this role in this region?" |
| Data/analytics leadership | "Where's the market moving, and what does that mean for hiring?" |

## 3. Scope

**What this covers**: salary benchmarking and prediction for data,
analytics, ML, and BI roles worldwide, with a specific focus on India,
using observations from 2020-2025 across the two source files I had.

**What this does NOT cover** (on purpose, not because I forgot):
- Pulling in live job postings - there's no API hooked up here. Adding
  something like Adzuna or LinkedIn is a real option later, just not built.
- Actual skills-based analysis - the source data has no skills column at
  all, only job titles. The title-keyword tags I built are a stand-in, not
  the real thing, and I say so wherever they show up.
- Tracking one person's career over time - there's no person-level ID in
  the data, so anything I call "career progression" is really a group-level
  comparison, not tracking individuals.
- Telling people how to negotiate their salary - this is a benchmarking
  tool, not advice. I kept it that way on purpose.

## 4. What this project needed to deliver

| ID | What it needed to do | Where it got built |
|---|---|---|
| FR1 | A clean, deduplicated, validated salary table | Phase 1 |
| FR2 | A queryable database with a documented schema | Phase 2 |
| FR3 | Reusable SQL queries covering distribution, trends, premiums, geography, career progression | Phase 3 |
| FR4 | Business insights backed by actual statistical tests, not guesses | Phase 4 |
| FR5 | ML-ready features, each one documented with how reliable it is | Phase 5 |
| FR6 | Salary prediction - both a number and a bracket | Phase 6 |
| FR7 | A role/skill recommender for career planning | Phase 6 |
| FR8 | Dashboards for different audiences (execs, recruiters, etc.) | Phase 7 |
| FR9 | A public demo anyone can try | Phase 9 |

## 5. How it needed to be built

- **You should be able to trace every number back to a decision.** Every
  cleaning/imputation choice is logged and written down (`logger.py` +
  `validation.py` from Phase 1, plus `data_dictionary.md`).
- **Every phase should be re-runnable from scratch** with a single set of
  commands, using just the raw CSVs as input.
- **Being honest matters more than looking polished.** Known limitations -
  leakage checks, small-sample warnings, proxy features - are written right
  next to the numbers they affect, not hidden in a footnote somewhere. This
  was a real requirement I held myself to, not an afterthought.

## 6. How I know it worked

- Data quality: zero unresolved critical validation failures at the
  staging step (confirmed - see `data/quality_reports/`).
- Model performance: regression R² and classification accuracy are both
  reported and explained, not just reported as a bare number (R²≈0.465,
  38.8% exact-band / 75.0% within-one-band - full detail in
  `docs/ml_model_card.md`).
- All 9 phases in the roadmap are done, with working, re-runnable code and
  matching docs (tracked in the root `README.md` roadmap table).

## 7. Assumptions I'm making

- `fact_salary_unified.csv` is the main source of truth; `salaries_clean.csv`
  is kept separate as a benchmark set, not merged in (this decision is
  explained in Phase 1).
- The cost-of-living index numbers are placeholders, not from a real paid
  API (Phase 5).
- I didn't have xgboost/lightgbm/shap installed while building this, so
  anything that depends on them is written as exact commands to run on a
  machine that has them, instead of something I actually ran here.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
