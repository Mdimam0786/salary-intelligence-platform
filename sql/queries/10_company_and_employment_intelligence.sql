-- ============================================================
-- 10_company_and_employment_intelligence.sql
-- Business theme: "How does the TYPE of company and the TYPE of
-- contract change what people get paid?"
--
-- This file answers questions an HR person or job-seeker asks a lot:
-- does company size matter, is contract work worth it, which combination
-- of company size + role pays best, and so on.
-- ============================================================

-- Q96: Basic company-size summary -- count, average, median salary
SELECT
    company_size,
    COUNT(*)                                                          AS n,
    ROUND(AVG(salary_usd), 0)                                         AS avg_salary,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary,
    ROUND(STDDEV(salary_usd), 0)                                      AS stddev_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY company_size
ORDER BY median_salary DESC;

-- Q97: Company-size PAY PREMIUM vs the overall market median
-- (turns raw numbers into a "X% above/below average" business metric)
WITH overall AS (
    SELECT (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS overall_median
    FROM vw_salary_enriched WHERE is_salary_outlier = FALSE
),
by_size AS (
    SELECT company_size, (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS size_median
    FROM vw_salary_enriched WHERE is_salary_outlier = FALSE
    GROUP BY company_size
)
SELECT
    b.company_size,
    ROUND(b.size_median, 0) AS median_salary,
    ROUND(o.overall_median, 0) AS market_median,
    ROUND(100.0 * (b.size_median - o.overall_median) / o.overall_median, 1) AS pct_vs_market
FROM by_size b
CROSS JOIN overall o
ORDER BY pct_vs_market DESC;

-- Q98: Employment-type summary -- Full-time vs Part-time vs Contract vs Freelance
SELECT
    employment_type,
    COUNT(*)                                                          AS n,
    ROUND(AVG(salary_usd), 0)                                         AS avg_salary,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY employment_type
ORDER BY median_salary DESC;

-- Q99: PIVOT -- company_size down the side, employment_type across the top,
-- headcount in the middle (do small companies hire more contractors?)
SELECT
    company_size,
    COUNT(*) FILTER (WHERE employment_type = 'Full-time') AS full_time,
    COUNT(*) FILTER (WHERE employment_type = 'Part-time') AS part_time,
    COUNT(*) FILTER (WHERE employment_type = 'Contract')  AS contract,
    COUNT(*) FILTER (WHERE employment_type = 'Freelance') AS freelance
FROM vw_salary_enriched
GROUP BY company_size
ORDER BY company_size;

-- Q100: Best-paying role_family PER company size (Top 3 each, using RANK)
WITH ranked AS (
    SELECT
        company_size,
        role_family,
        ROUND(AVG(salary_usd), 0) AS avg_salary,
        RANK() OVER (PARTITION BY company_size ORDER BY AVG(salary_usd) DESC) AS rnk
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY company_size, role_family
)
SELECT company_size, role_family, avg_salary, rnk
FROM ranked
WHERE rnk <= 3
ORDER BY company_size, rnk;

-- Q101: Remote-work adoption RATE by company size (percentage, not raw count,
-- so small and large companies are comparable on the same scale)
SELECT
    company_size,
    COUNT(*) AS n_total,
    COUNT(*) FILTER (WHERE remote_status = 'Remote') AS n_remote,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*), 1) AS pct_remote
FROM vw_salary_enriched
GROUP BY company_size
ORDER BY pct_remote DESC;

-- Q102: Contract/Freelance PAY GAP vs Full-time, by role_family
-- (are contractors paid more per the same role, to offset no benefits?)
SELECT
    role_family,
    ROUND(AVG(salary_usd) FILTER (WHERE employment_type = 'Full-time'), 0) AS full_time_avg,
    ROUND(AVG(salary_usd) FILTER (WHERE employment_type IN ('Contract','Freelance')), 0) AS contract_freelance_avg,
    ROUND(
      100.0 * (AVG(salary_usd) FILTER (WHERE employment_type IN ('Contract','Freelance'))
               - AVG(salary_usd) FILTER (WHERE employment_type = 'Full-time'))
      / NULLIF(AVG(salary_usd) FILTER (WHERE employment_type = 'Full-time'), 0), 1
    ) AS pct_gap
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
HAVING COUNT(*) FILTER (WHERE employment_type IN ('Contract','Freelance')) >= 5
ORDER BY pct_gap DESC;

-- Q103: Company-size trend over time -- did large companies grow their
-- headcount share in the dataset year over year?
WITH yearly AS (
    SELECT work_year, company_size, COUNT(*) AS n
    FROM vw_salary_enriched
    GROUP BY work_year, company_size
)
SELECT
    work_year,
    company_size,
    n,
    ROUND(100.0 * n / SUM(n) OVER (PARTITION BY work_year), 1) AS pct_of_year
FROM yearly
ORDER BY work_year, company_size;

-- Q104: Seniority mix PER company size (do large companies skew senior,
-- small companies skew junior, or is it flat?) -- pivot style
SELECT
    company_size,
    COUNT(*) FILTER (WHERE experience_level = 'Entry-level') AS entry_level,
    COUNT(*) FILTER (WHERE experience_level = 'Mid-level')   AS mid_level,
    COUNT(*) FILTER (WHERE experience_level = 'Senior')      AS senior,
    COUNT(*) FILTER (WHERE experience_level = 'Executive')   AS executive
FROM vw_salary_enriched
GROUP BY company_size
ORDER BY company_size;

-- Q105: Pay variability (coefficient of variation) BY company size --
-- a statistics-flavoured way to ask "which company size pays the most
-- INCONSISTENTLY" (high CV = wide range, low CV = tight and predictable)
SELECT
    company_size,
    ROUND(AVG(salary_usd), 0)                                     AS avg_salary,
    ROUND(STDDEV(salary_usd), 0)                                  AS stddev_salary,
    ROUND(100.0 * STDDEV(salary_usd) / NULLIF(AVG(salary_usd), 0), 1) AS coefficient_of_variation_pct
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY company_size
ORDER BY coefficient_of_variation_pct DESC;

-- Q106: Company size x region combination that pays the best (which
-- pairing should a job-seeker target?)
SELECT
    company_size,
    region,
    COUNT(*) AS n,
    ROUND(AVG(salary_usd), 0) AS avg_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY company_size, region
HAVING COUNT(*) >= 15
ORDER BY avg_salary DESC
LIMIT 15;

-- Q107: Data source split by company size -- lineage-style check, useful
-- for the Data Quality page (are large-company rows mostly self-reported
-- salaries, or mostly scraped job-ad ranges?)
SELECT
    company_size,
    data_source,
    measurement_type,
    COUNT(*) AS n
FROM vw_salary_enriched
GROUP BY company_size, data_source, measurement_type
ORDER BY company_size, n DESC;

-- Q108: Running rank of company sizes by median salary, per year (does the
-- ranking ever flip, e.g. Small overtakes Medium in some year?)
WITH yearly_median AS (
    SELECT
        work_year,
        company_size,
        (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS median_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year, company_size
)
SELECT
    work_year,
    company_size,
    ROUND(median_salary, 0) AS median_salary,
    RANK() OVER (PARTITION BY work_year ORDER BY median_salary DESC) AS rank_this_year
FROM yearly_median
ORDER BY work_year, rank_this_year;

-- Q109: Company-size KPI card summary in ONE row per size, ready to bind
-- straight to a Power BI card visual (multiple business metrics together)
SELECT
    company_size,
    COUNT(*)                                                          AS headcount,
    ROUND(AVG(salary_usd), 0)                                         AS avg_salary,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*), 1) AS pct_remote,
    ROUND(100.0 * COUNT(*) FILTER (WHERE experience_level = 'Senior') / COUNT(*), 1) AS pct_senior
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY company_size
ORDER BY avg_salary DESC;

-- Q110: Self-join example -- compare EVERY pair of company sizes side by
-- side on median salary, to build a simple "who pays more than who" table
-- (self-joins come up often in interview SQL rounds)
WITH by_size AS (
    SELECT company_size, (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS median_salary
    FROM vw_salary_enriched WHERE is_salary_outlier = FALSE
    GROUP BY company_size
)
SELECT
    a.company_size AS company_size_a,
    b.company_size AS company_size_b,
    ROUND(a.median_salary - b.median_salary, 0) AS a_minus_b_salary_diff
FROM by_size a
JOIN by_size b ON a.company_size <> b.company_size
ORDER BY a.company_size, b.company_size;
