-- ============================================================
-- 03_trends_yoy_and_moving_average.sql
-- Business theme: "Is this role/country/skill getting more or less
-- valuable over time?" Uses LAG/LEAD and window frames.
-- ============================================================

-- Q21: Year-over-year median salary growth, overall
WITH yearly AS (
    SELECT work_year,
           (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS median_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year
)
SELECT
    work_year,
    ROUND(median_salary, 0) AS median_salary,
    ROUND(median_salary - LAG(median_salary) OVER (ORDER BY work_year), 0) AS yoy_change_usd,
    ROUND(100.0 * (median_salary - LAG(median_salary) OVER (ORDER BY work_year))
          / NULLIF(LAG(median_salary) OVER (ORDER BY work_year), 0), 2) AS yoy_pct_change
FROM yearly
ORDER BY work_year;

-- Q22: YoY growth by role family - "which roles are growing in value fastest?"
WITH yearly_role AS (
    SELECT work_year, role_family,
           AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year, role_family
)
SELECT
    role_family, work_year,
    ROUND(avg_salary, 0) AS avg_salary,
    ROUND(100.0 * (avg_salary - LAG(avg_salary) OVER (PARTITION BY role_family ORDER BY work_year))
          / NULLIF(LAG(avg_salary) OVER (PARTITION BY role_family ORDER BY work_year), 0), 2) AS yoy_pct_change
FROM yearly_role
ORDER BY role_family, work_year;

-- Q23: 3-year moving average salary trend, overall market
WITH yearly AS (
    SELECT work_year, AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year
)
SELECT
    work_year,
    ROUND(avg_salary, 0) AS avg_salary,
    ROUND(AVG(avg_salary) OVER (
        ORDER BY work_year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 0) AS moving_avg_3yr
FROM yearly
ORDER BY work_year;

-- Q24: Hiring velocity - YoY change in observation COUNT (proxy for job-posting volume)
-- by role family. Rising count = growing demand; falling count = cooling demand.
WITH yearly_counts AS (
    SELECT work_year, role_family, COUNT(*) AS n
    FROM vw_salary_enriched
    GROUP BY work_year, role_family
)
SELECT
    role_family, work_year, n,
    n - LAG(n) OVER (PARTITION BY role_family ORDER BY work_year) AS hiring_velocity_change,
    ROUND(100.0 * (n - LAG(n) OVER (PARTITION BY role_family ORDER BY work_year))
          / NULLIF(LAG(n) OVER (PARTITION BY role_family ORDER BY work_year), 0), 1) AS hiring_velocity_pct
FROM yearly_counts
ORDER BY role_family, work_year;

-- Q25: Cumulative running total of observations by year (market growth curve)
WITH yearly_counts AS (
    SELECT work_year, COUNT(*) AS n
    FROM vw_salary_enriched
    GROUP BY work_year
)
SELECT
    work_year, n,
    SUM(n) OVER (ORDER BY work_year) AS cumulative_n
FROM yearly_counts
ORDER BY work_year;

-- Q26: First vs. most recent year median salary per role family (simple growth headline stat)
WITH yearly_role AS (
    SELECT work_year, role_family,
           (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS median_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year, role_family
),
bounds AS (
    SELECT role_family, MIN(work_year) AS first_year, MAX(work_year) AS last_year
    FROM yearly_role
    GROUP BY role_family
)
SELECT
    b.role_family,
    ROUND(y1.median_salary, 0) AS median_salary_first_year,
    ROUND(y2.median_salary, 0) AS median_salary_last_year,
    ROUND(100.0 * (y2.median_salary - y1.median_salary) / NULLIF(y1.median_salary, 0), 1) AS total_growth_pct
FROM bounds b
JOIN yearly_role y1 ON y1.role_family = b.role_family AND y1.work_year = b.first_year
JOIN yearly_role y2 ON y2.role_family = b.role_family AND y2.work_year = b.last_year
ORDER BY total_growth_pct DESC;

-- Q27: LEAD() lookahead - what did the NEXT year's median salary become (for forecasting features)
WITH yearly AS (
    SELECT work_year, AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year
)
SELECT
    work_year, ROUND(avg_salary, 0) AS avg_salary,
    ROUND(LEAD(avg_salary) OVER (ORDER BY work_year), 0) AS next_year_avg_salary
FROM yearly
ORDER BY work_year;

-- Q28: Rolling rank changes - did a country's salary rank improve or decline over time?
WITH yearly_country AS (
    SELECT work_year, country, AVG(salary_usd) AS avg_salary, COUNT(*) AS n
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year, country
    HAVING COUNT(*) >= 10
),
ranked AS (
    SELECT *, RANK() OVER (PARTITION BY work_year ORDER BY avg_salary DESC) AS yearly_rank
    FROM yearly_country
)
SELECT
    country, work_year, yearly_rank,
    LAG(yearly_rank) OVER (PARTITION BY country ORDER BY work_year) AS prior_year_rank,
    LAG(yearly_rank) OVER (PARTITION BY country ORDER BY work_year) - yearly_rank AS rank_improvement
FROM ranked
ORDER BY country, work_year;

-- Q29: Technology/role "growth index" - combines hiring velocity + salary growth into one score
WITH yearly_role AS (
    SELECT work_year, role_family,
           COUNT(*) AS n,
           AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year, role_family
),
growth AS (
    SELECT
        role_family, work_year,
        100.0 * (n - LAG(n) OVER (PARTITION BY role_family ORDER BY work_year))
            / NULLIF(LAG(n) OVER (PARTITION BY role_family ORDER BY work_year), 0)      AS headcount_growth_pct,
        100.0 * (avg_salary - LAG(avg_salary) OVER (PARTITION BY role_family ORDER BY work_year))
            / NULLIF(LAG(avg_salary) OVER (PARTITION BY role_family ORDER BY work_year), 0) AS salary_growth_pct
    FROM yearly_role
)
SELECT
    role_family, work_year,
    ROUND(headcount_growth_pct, 1) AS headcount_growth_pct,
    ROUND(salary_growth_pct, 1)    AS salary_growth_pct,
    ROUND(COALESCE(headcount_growth_pct, 0) * 0.5 + COALESCE(salary_growth_pct, 0) * 0.5, 1) AS technology_growth_index
FROM growth
WHERE work_year = (SELECT MAX(work_year) FROM vw_salary_enriched)
ORDER BY technology_growth_index DESC;

-- Q30: Remote adoption trend over years (remote_ratio proxy: % of rows fully remote)
SELECT
    work_year,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*), 1) AS pct_fully_remote,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Hybrid') / COUNT(*), 1) AS pct_hybrid,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'On-site') / COUNT(*), 1) AS pct_onsite
FROM vw_salary_enriched
GROUP BY work_year
ORDER BY work_year;
