-- ============================================================
-- 09_salary_bands_pivoting_cohorts.sql
-- Business theme: "Put every observation into a simple salary band,
-- turn long rows into wide pivot tables, and track cohorts over time."
--
-- Why this file exists: bands, pivots, and cohorts are three of the
-- most common things a recruiter or HR person actually asks for
-- ("show me how many people are in each pay band", "show me role vs
-- experience in one table", "did this year's cohort get paid more
-- than last year's cohort"). They also show up a lot in interviews
-- because they combine CASE WHEN, FILTER, and window functions.
-- ============================================================

-- Q81: Build the salary band itself using CASE WHEN (this band is reused
-- by almost every query below, so read this one first)
SELECT
    fact_id,
    salary_usd,
    CASE
        WHEN salary_usd <  50000                        THEN '1. Under 50K'
        WHEN salary_usd >= 50000  AND salary_usd < 100000 THEN '2. 50K - 100K'
        WHEN salary_usd >= 100000 AND salary_usd < 150000 THEN '3. 100K - 150K'
        WHEN salary_usd >= 150000 AND salary_usd < 200000 THEN '4. 150K - 200K'
        WHEN salary_usd >= 200000                        THEN '5. 200K+'
    END AS salary_band
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE;

-- Q82: Same band, but built with NTILE(5) instead -- this gives 5 EQUAL-SIZE
-- groups by rank instead of fixed dollar cutoffs. Good talking point in an
-- interview: CASE WHEN bands are business-friendly (fixed dollar meaning),
-- NTILE bands are statistically balanced (same headcount per band).
SELECT
    fact_id,
    salary_usd,
    NTILE(5) OVER (ORDER BY salary_usd) AS salary_quintile
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE;

-- Q83: How many people sit in each salary band, plus % of total
-- (the basic "band distribution" chart every dashboard needs)
WITH banded AS (
    SELECT
        CASE
            WHEN salary_usd <  50000                        THEN '1. Under 50K'
            WHEN salary_usd >= 50000  AND salary_usd < 100000 THEN '2. 50K - 100K'
            WHEN salary_usd >= 100000 AND salary_usd < 150000 THEN '3. 100K - 150K'
            WHEN salary_usd >= 150000 AND salary_usd < 200000 THEN '4. 150K - 200K'
            WHEN salary_usd >= 200000                        THEN '5. 200K+'
        END AS salary_band
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
)
SELECT
    salary_band,
    COUNT(*) AS n_people,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_total
FROM banded
GROUP BY salary_band
ORDER BY salary_band;

-- Q84: PIVOT #1 -- role_family down the side, experience_level across the
-- top, average salary in the middle. Postgres has no native PIVOT command,
-- so we build it the standard way: FILTER (WHERE ...) inside each aggregate.
SELECT
    role_family,
    ROUND(AVG(salary_usd) FILTER (WHERE experience_level = 'Entry-level'), 0) AS entry_level,
    ROUND(AVG(salary_usd) FILTER (WHERE experience_level = 'Mid-level'),   0) AS mid_level,
    ROUND(AVG(salary_usd) FILTER (WHERE experience_level = 'Senior'),      0) AS senior,
    ROUND(AVG(salary_usd) FILTER (WHERE experience_level = 'Executive'),   0) AS executive
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY role_family;

-- Q85: PIVOT #2 -- region down the side, work_year across the top, median
-- salary in the middle. Shows how each region moved year over year in one
-- table instead of scrolling a long list.
SELECT
    region,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd) FILTER (WHERE work_year = 2022))::numeric, 0) AS y2022,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd) FILTER (WHERE work_year = 2023))::numeric, 0) AS y2023,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd) FILTER (WHERE work_year = 2024))::numeric, 0) AS y2024,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd) FILTER (WHERE work_year = 2025))::numeric, 0) AS y2025
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY region
ORDER BY region;

-- Q86: PIVOT #3 -- remote status vs company size, counting headcount in
-- each cell (answers "do big companies allow remote more than small ones?")
SELECT
    company_size,
    COUNT(*) FILTER (WHERE remote_status = 'On-site') AS on_site,
    COUNT(*) FILTER (WHERE remote_status = 'Hybrid')  AS hybrid,
    COUNT(*) FILTER (WHERE remote_status = 'Remote')  AS remote
FROM vw_salary_enriched
GROUP BY company_size
ORDER BY company_size;

-- Q87: Salary band MIGRATION MATRIX -- for a role family, how does the mix
-- of bands change from the earliest year in the data to the latest year?
-- This is the classic "cohort" question: did the population shift upward?
WITH bounds AS (
    SELECT MIN(work_year) AS first_year, MAX(work_year) AS last_year FROM vw_salary_enriched
),
banded AS (
    SELECT
        role_family,
        work_year,
        CASE
            WHEN salary_usd <  50000                        THEN '1. Under 50K'
            WHEN salary_usd >= 50000  AND salary_usd < 100000 THEN '2. 50K - 100K'
            WHEN salary_usd >= 100000 AND salary_usd < 150000 THEN '3. 100K - 150K'
            WHEN salary_usd >= 150000 AND salary_usd < 200000 THEN '4. 150K - 200K'
            WHEN salary_usd >= 200000                        THEN '5. 200K+'
        END AS salary_band
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
)
SELECT
    b.role_family,
    b.salary_band,
    COUNT(*) FILTER (WHERE b.work_year = bd.first_year) AS n_first_year,
    COUNT(*) FILTER (WHERE b.work_year = bd.last_year)  AS n_last_year
FROM banded b
CROSS JOIN bounds bd
GROUP BY b.role_family, b.salary_band
ORDER BY b.role_family, b.salary_band;

-- Q88: COHORT ANALYSIS -- group people into a "cohort" by the year they
-- first appear in the data for their role_family, then track the median
-- salary of that cohort's role_family in every following year. This is the
-- same idea as a customer-retention cohort table, applied to salary data.
WITH cohort_start AS (
    SELECT role_family, MIN(work_year) AS cohort_year
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY role_family
)
SELECT
    cs.role_family,
    cs.cohort_year,
    v.work_year,
    (v.work_year - cs.cohort_year) AS years_since_cohort_start,
    COUNT(*) AS n_observations,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY v.salary_usd))::numeric, 0) AS median_salary
FROM cohort_start cs
JOIN vw_salary_enriched v ON v.role_family = cs.role_family
WHERE v.is_salary_outlier = FALSE
GROUP BY cs.role_family, cs.cohort_year, v.work_year
ORDER BY cs.role_family, v.work_year;

-- Q89: RUNNING TOTAL of headcount by year, split by salary band
-- (SUM() OVER with a window frame -- a "running total" pattern)
WITH banded AS (
    SELECT
        work_year,
        CASE
            WHEN salary_usd <  50000                        THEN '1. Under 50K'
            WHEN salary_usd >= 50000  AND salary_usd < 100000 THEN '2. 50K - 100K'
            WHEN salary_usd >= 100000 AND salary_usd < 150000 THEN '3. 100K - 150K'
            WHEN salary_usd >= 150000 AND salary_usd < 200000 THEN '4. 150K - 200K'
            WHEN salary_usd >= 200000                        THEN '5. 200K+'
        END AS salary_band
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
),
yearly AS (
    SELECT salary_band, work_year, COUNT(*) AS n_this_year
    FROM banded
    GROUP BY salary_band, work_year
)
SELECT
    salary_band,
    work_year,
    n_this_year,
    SUM(n_this_year) OVER (PARTITION BY salary_band ORDER BY work_year
                            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total_headcount
FROM yearly
ORDER BY salary_band, work_year;

-- Q90: What share of EACH role_family falls into the top band (200K+)?
-- Good "who has the most high-earners" business question.
WITH banded AS (
    SELECT
        role_family,
        CASE WHEN salary_usd >= 200000 THEN 1 ELSE 0 END AS is_top_band
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
)
SELECT
    role_family,
    COUNT(*) AS n_total,
    SUM(is_top_band) AS n_top_band,
    ROUND(100.0 * SUM(is_top_band) / COUNT(*), 1) AS pct_top_band
FROM banded
GROUP BY role_family
ORDER BY pct_top_band DESC;

-- Q91: Experience-level cohort -- track median salary for people who
-- started (earliest year seen) as "Entry-level" vs everyone else, to see
-- whether the entry-level cohort's role_family pay is rising over time.
WITH entry_role_families AS (
    SELECT DISTINCT role_family
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE AND experience_level = 'Entry-level'
)
SELECT
    v.work_year,
    v.experience_level,
    COUNT(*) AS n,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY v.salary_usd))::numeric, 0) AS median_salary
FROM vw_salary_enriched v
JOIN entry_role_families erf ON erf.role_family = v.role_family
WHERE v.is_salary_outlier = FALSE
GROUP BY v.work_year, v.experience_level
ORDER BY v.work_year, v.experience_level;

-- Q92: Salary band cross-tabbed with employment_type (pivot #4) --
-- shows if Contract/Freelance work skews toward lower or higher bands.
SELECT
    CASE
        WHEN salary_usd <  50000                        THEN '1. Under 50K'
        WHEN salary_usd >= 50000  AND salary_usd < 100000 THEN '2. 50K - 100K'
        WHEN salary_usd >= 100000 AND salary_usd < 150000 THEN '3. 100K - 150K'
        WHEN salary_usd >= 150000 AND salary_usd < 200000 THEN '4. 150K - 200K'
        WHEN salary_usd >= 200000                        THEN '5. 200K+'
    END AS salary_band,
    COUNT(*) FILTER (WHERE employment_type = 'Full-time') AS full_time,
    COUNT(*) FILTER (WHERE employment_type = 'Part-time') AS part_time,
    COUNT(*) FILTER (WHERE employment_type = 'Contract')  AS contract,
    COUNT(*) FILTER (WHERE employment_type = 'Freelance') AS freelance
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY salary_band
ORDER BY salary_band;

-- Q93: Band-to-band movement year over year for the SAME role_family +
-- experience_level combination (a simplified "did average pay move up a
-- band" check, since we cannot track one real person across years)
WITH yearly_band AS (
    SELECT
        role_family,
        experience_level,
        work_year,
        ROUND(AVG(salary_usd), 0) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE AND experience_level IS NOT NULL
    GROUP BY role_family, experience_level, work_year
)
SELECT
    role_family,
    experience_level,
    work_year,
    avg_salary,
    LAG(avg_salary) OVER (PARTITION BY role_family, experience_level ORDER BY work_year) AS prev_year_avg_salary,
    ROUND(avg_salary - LAG(avg_salary) OVER (PARTITION BY role_family, experience_level ORDER BY work_year), 0) AS change_vs_prev_year
FROM yearly_band
ORDER BY role_family, experience_level, work_year;

-- Q94: Median salary band per country, shown as a simple label instead of
-- raw numbers -- handy for a map tooltip in Power BI ("this country pays
-- in the 100K-150K band on average")
WITH country_median AS (
    SELECT
        country,
        (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS median_salary,
        COUNT(*) AS n
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY country
    HAVING COUNT(*) >= 20
)
SELECT
    country,
    n,
    ROUND(median_salary, 0) AS median_salary,
    CASE
        WHEN median_salary <  50000                        THEN '1. Under 50K'
        WHEN median_salary >= 50000  AND median_salary < 100000 THEN '2. 50K - 100K'
        WHEN median_salary >= 100000 AND median_salary < 150000 THEN '3. 100K - 150K'
        WHEN median_salary >= 150000 AND median_salary < 200000 THEN '4. 150K - 200K'
        WHEN median_salary >= 200000                        THEN '5. 200K+'
    END AS country_salary_band
FROM country_median
ORDER BY median_salary DESC;

-- Q95: Cohort SIZE trend -- for each role_family, is the number of new
-- observations per year growing (a rough proxy for "is this role hot in
-- the job market right now")
SELECT
    role_family,
    work_year,
    COUNT(*) AS n_observations,
    ROUND(
      100.0 * (COUNT(*) - LAG(COUNT(*)) OVER (PARTITION BY role_family ORDER BY work_year))
      / NULLIF(LAG(COUNT(*)) OVER (PARTITION BY role_family ORDER BY work_year), 0), 1
    ) AS pct_change_vs_prev_year
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family, work_year
ORDER BY role_family, work_year;
