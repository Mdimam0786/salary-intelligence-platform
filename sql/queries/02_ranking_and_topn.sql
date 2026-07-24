-- ============================================================
-- 02_ranking_and_topn.sql
-- Business theme: "Who/what is #1, and how do we build a dynamic Top-N
-- that Power BI's Field Parameters can drive?"
-- ============================================================

-- Q11: Top 10 highest-paying countries by median salary (min 30 observations for reliability)
SELECT
    country,
    COUNT(*)                                                          AS n,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY country
HAVING COUNT(*) >= 30
ORDER BY median_salary DESC
LIMIT 10;

-- Q12: Bottom 10 paying countries (same reliability threshold)
SELECT
    country,
    COUNT(*)                                                          AS n,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY country
HAVING COUNT(*) >= 30
ORDER BY median_salary ASC
LIMIT 10;

-- Q13: RANK() vs DENSE_RANK() vs ROW_NUMBER() comparison for role families by median salary
-- (interview favorite: explain the difference in ties)
WITH role_medians AS (
    SELECT role_family,
           (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS median_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY role_family
)
SELECT
    role_family,
    ROUND(median_salary, 0) AS median_salary,
    RANK()       OVER (ORDER BY median_salary DESC) AS rank_with_gaps,
    DENSE_RANK() OVER (ORDER BY median_salary DESC) AS dense_rank_no_gaps,
    ROW_NUMBER() OVER (ORDER BY median_salary DESC) AS row_num_unique
FROM role_medians
ORDER BY median_salary DESC;

-- Q14: Dynamic Top-N per region (top 3 highest-paid role families within EACH region)
-- Powers Power BI's "Top N per category" pattern without hardcoding N in DAX.
WITH ranked AS (
    SELECT
        region,
        role_family,
        AVG(salary_usd) AS avg_salary,
        RANK() OVER (PARTITION BY region ORDER BY AVG(salary_usd) DESC) AS rnk
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY region, role_family
)
SELECT region, role_family, ROUND(avg_salary, 0) AS avg_salary, rnk
FROM ranked
WHERE rnk <= 3
ORDER BY region, rnk;

-- Q15: Top-paying city per country (highest median salary city, min 15 obs)
WITH city_medians AS (
    SELECT
        country, city,
        COUNT(*) AS n,
        (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS median_salary,
        ROW_NUMBER() OVER (PARTITION BY country ORDER BY COUNT(*) DESC) AS rn
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE AND city <> 'Unspecified'
    GROUP BY country, city
    HAVING COUNT(*) >= 15
)
SELECT country, city, n, ROUND(median_salary, 0) AS median_salary
FROM city_medians
WHERE rn = 1
ORDER BY median_salary DESC;

-- Q16: Percent of total headcount by role family (market share of the job market)
SELECT
    role_family,
    COUNT(*)                                              AS n,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)     AS pct_of_all_roles
FROM vw_salary_enriched
GROUP BY role_family
ORDER BY pct_of_all_roles DESC;

-- Q17: NTILE(4) salary quartile assignment per observation (for cohort analysis)
SELECT
    role_family,
    salary_usd,
    NTILE(4) OVER (PARTITION BY role_family ORDER BY salary_usd) AS salary_quartile
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE;

-- Q18: Rank countries within their region (regional leaderboard, not global)
WITH country_medians AS (
    SELECT
        region, country,
        (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS median_salary,
        COUNT(*) AS n
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY region, country
    HAVING COUNT(*) >= 20
)
SELECT
    region, country, ROUND(median_salary, 0) AS median_salary,
    RANK() OVER (PARTITION BY region ORDER BY median_salary DESC) AS regional_rank
FROM country_medians
ORDER BY region, regional_rank;

-- Q19: Top 5 job titles by observation count within each role family (most common titles)
WITH title_counts AS (
    SELECT
        role_family, job_title_raw, COUNT(*) AS n,
        ROW_NUMBER() OVER (PARTITION BY role_family ORDER BY COUNT(*) DESC) AS rn
    FROM vw_salary_enriched
    GROUP BY role_family, job_title_raw
)
SELECT role_family, job_title_raw, n
FROM title_counts
WHERE rn <= 5
ORDER BY role_family, n DESC;

-- Q20: Companies-size tier ranked by average salary (Large vs Medium vs Small)
SELECT
    company_size,
    COUNT(*)                    AS n,
    ROUND(AVG(salary_usd), 0)   AS avg_salary,
    RANK() OVER (ORDER BY AVG(salary_usd) DESC) AS rnk
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE AND company_size <> 'Unknown'
GROUP BY company_size;
