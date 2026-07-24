-- ============================================================
-- 07_career_progression_and_forecasting.sql
-- Business theme: career growth, role transitions, and demand forecasting.
--
-- IMPORTANT DATA LIMITATION:
-- This dataset has NO person-level identifier -- each row is an independent
-- salary observation, not a tracked individual across years. True
-- "career progression" (this specific person went from Analyst to Senior
-- Analyst) cannot be computed. The queries below instead build
-- COHORT-level and CROSS-SECTIONAL proxies, which is standard practice
-- when you don't have longitudinal individual data -- and I say so
-- explicitly here and in docs/data_dictionary.md, rather than letting it
-- look like something the data doesn't actually support.
-- ============================================================

-- Q63: Career ladder salary step-up table (Entry -> Executive), compounded
SELECT
    experience_level,
    seniority_rank,
    ROUND(AVG(salary_usd), 0) AS avg_salary,
    ROUND(100.0 * AVG(salary_usd) / FIRST_VALUE(AVG(salary_usd)) OVER (ORDER BY seniority_rank), 1)
        AS pct_of_entry_level_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE AND experience_level IS NOT NULL
GROUP BY experience_level, seniority_rank
ORDER BY seniority_rank;

-- Q64: Cross-sectional "role transition premium" -- e.g. Data Analyst -> Data Scientist
-- (proxy: average salary DIFFERENCE between two role families today, not a tracked individual move)
WITH role_avg AS (
    SELECT role_family, AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE AND role_family IN ('Data Analyst', 'Data Scientist')
    GROUP BY role_family
)
SELECT
    (SELECT avg_salary FROM role_avg WHERE role_family = 'Data Analyst')  AS avg_from_salary,
    (SELECT avg_salary FROM role_avg WHERE role_family = 'Data Scientist') AS avg_to_salary,
    ROUND(
        100.0 * (
            (SELECT avg_salary FROM role_avg WHERE role_family = 'Data Scientist')
            - (SELECT avg_salary FROM role_avg WHERE role_family = 'Data Analyst')
        ) / NULLIF((SELECT avg_salary FROM role_avg WHERE role_family = 'Data Analyst'), 0)
    , 1) AS transition_premium_pct;

-- Q65: Career Growth Score per role family (Executive median as multiple of Entry-level median)
WITH bounds AS (
    SELECT
        role_family,
        (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd) FILTER (WHERE experience_level = 'Entry-level'))::numeric AS entry_median,
        (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd) FILTER (WHERE experience_level = 'Executive'))::numeric   AS exec_median
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY role_family
)
SELECT
    role_family,
    ROUND(entry_median, 0) AS entry_median,
    ROUND(exec_median, 0)  AS exec_median,
    ROUND(exec_median / NULLIF(entry_median, 0), 2) AS career_growth_multiple
FROM bounds
WHERE entry_median IS NOT NULL AND exec_median IS NOT NULL
ORDER BY career_growth_multiple DESC;

-- Q66: Role Saturation Index -- ratio of Senior+Executive to Entry+Mid within each role family
-- (a high ratio suggests a role has matured / fewer entry-level openings relative to senior demand)
SELECT
    role_family,
    COUNT(*) FILTER (WHERE seniority_rank >= 3) AS n_senior_plus,
    COUNT(*) FILTER (WHERE seniority_rank <= 2) AS n_entry_mid,
    ROUND(
        1.0 * COUNT(*) FILTER (WHERE seniority_rank >= 3)
        / NULLIF(COUNT(*) FILTER (WHERE seniority_rank <= 2), 0), 2
    ) AS role_saturation_index
FROM vw_salary_enriched
WHERE experience_level IS NOT NULL
GROUP BY role_family
ORDER BY role_saturation_index DESC;

-- Q67: Candidate Value Score -- percentile rank example using the fn_salary_percentile_rank() function
-- (e.g. "where does a $150,000 Data Scientist salary rank?")
SELECT salary_dw.fn_salary_percentile_rank(150000, 'Data Scientist') AS percentile_rank;

-- Q68: Country salary competitiveness index example using fn_country_salary_index()
SELECT
    country,
    salary_dw.fn_country_salary_index(country) AS salary_competitiveness_index
FROM (SELECT DISTINCT country FROM vw_salary_enriched) c
ORDER BY salary_competitiveness_index DESC
LIMIT 15;

-- Q69: RECURSIVE CTE -- 3-year salary forecast per role family, compounding each role's own
-- historical average YoY growth rate forward (simple exponential projection, documented as
-- a naive baseline -- the real forecasting model lives in Phase 6 ML / demand forecasting).
WITH RECURSIVE yearly AS (
    SELECT work_year, role_family, AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year, role_family
),
growth_rates AS (
    SELECT
        role_family,
        AVG(pct_change) AS avg_yoy_growth_rate
    FROM (
        SELECT
            role_family,
            (avg_salary - LAG(avg_salary) OVER (PARTITION BY role_family ORDER BY work_year))
                / NULLIF(LAG(avg_salary) OVER (PARTITION BY role_family ORDER BY work_year), 0) AS pct_change
        FROM yearly
    ) t
    WHERE pct_change IS NOT NULL
    GROUP BY role_family
),
latest AS (
    SELECT DISTINCT ON (role_family) role_family, work_year AS proj_year, avg_salary AS proj_salary
    FROM yearly
    ORDER BY role_family, work_year DESC
),
forecast AS (
    SELECT role_family, proj_year, proj_salary, 0 AS steps_ahead FROM latest
    UNION ALL
    SELECT
        f.role_family, f.proj_year + 1,
        f.proj_salary * (1 + COALESCE(g.avg_yoy_growth_rate, 0)),
        f.steps_ahead + 1
    FROM forecast f
    JOIN growth_rates g ON g.role_family = f.role_family
    WHERE f.steps_ahead < 3
)
SELECT role_family, proj_year, ROUND(proj_salary, 0) AS projected_avg_salary, steps_ahead
FROM forecast
WHERE steps_ahead > 0
ORDER BY role_family, proj_year;

-- Q70: Career Opportunity Score -- composite of headcount growth + salary growth + entry-level share
WITH latest_year AS (SELECT MAX(work_year) AS yr FROM vw_salary_enriched),
role_stats AS (
    SELECT
        role_family,
        COUNT(*) FILTER (WHERE experience_level = 'Entry-level') AS n_entry,
        COUNT(*) AS n_total,
        AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE AND work_year = (SELECT yr FROM latest_year)
    GROUP BY role_family
)
SELECT
    role_family,
    ROUND(100.0 * n_entry / NULLIF(n_total, 0), 1) AS pct_entry_level_openings,
    ROUND(avg_salary, 0) AS avg_salary,
    ROUND(
        (100.0 * n_entry / NULLIF(n_total, 0)) * 0.5
        + (100.0 * avg_salary / (SELECT AVG(salary_usd) FROM vw_salary_enriched WHERE is_salary_outlier=FALSE)) * 0.5
    , 1) AS career_opportunity_score
FROM role_stats
ORDER BY career_opportunity_score DESC;

-- Q71: Experience-level distribution shift over time (are companies hiring more senior or more junior?)
SELECT
    work_year,
    experience_level,
    COUNT(*) AS n,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY work_year), 1) AS pct_within_year
FROM vw_salary_enriched
WHERE experience_level IS NOT NULL
GROUP BY work_year, experience_level
ORDER BY work_year, experience_level;

-- Q72: Highest "step-up" role transition candidates -- generalized version of Q64 for ALL role pairs
-- BUG I FOUND (and the fix): the first version of this query joined
-- vw_salary_enriched directly to itself on role_family <> role_family,
-- with the comment "O(n^2) over 12 role families = 144 rows, fine at this
-- scale". That comment was wrong -- the join runs on the RAW 70,092-row
-- table, not on 12 pre-aggregated rows, so it built the full cross
-- product of every row in role A against every row in role B *before*
-- GROUP BY could reduce it. For the two biggest role families alone that
-- is tens of millions of intermediate rows for a single pair, and there
-- are 132 ordered pairs -- it hung for minutes against the real warehouse
-- instead of returning in under a second. The fix: aggregate each role
-- family down to ONE row first in a CTE, then self-join the resulting
-- 12-row table (132 combinations, which really is "fine at this scale").
WITH role_avg AS (
    SELECT role_family, AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY role_family
)
SELECT
    a.role_family AS from_role,
    b.role_family AS to_role,
    ROUND(b.avg_salary - a.avg_salary, 0) AS avg_salary_uplift_usd
FROM role_avg a
JOIN role_avg b ON a.role_family <> b.role_family
WHERE b.avg_salary > a.avg_salary
ORDER BY avg_salary_uplift_usd DESC
LIMIT 15;
