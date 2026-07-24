-- ============================================================
-- 01_salary_distribution.sql
-- Business theme: "What does the salary distribution actually look like?"
-- All queries run against salary_dw.vw_salary_enriched.
-- ============================================================

-- Q01: Overall salary distribution summary (non-outlier records only)
SELECT
    COUNT(*)                                                            AS n,
    ROUND(AVG(salary_usd), 0)                                            AS mean_salary,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0)    AS median_salary,
    ROUND(STDDEV(salary_usd), 0)                                         AS stddev_salary,
    ROUND(MIN(salary_usd), 0)                                            AS min_salary,
    ROUND(MAX(salary_usd), 0)                                            AS max_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE;

-- Q02: Full percentile ladder (p10 through p99) - "what salary do I need to be top 10%?"
SELECT
    ROUND((PERCENTILE_CONT(0.10) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p10,
    ROUND((PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p25,
    ROUND((PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p50_median,
    ROUND((PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p75,
    ROUND((PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p90,
    ROUND((PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p99
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE;

-- Q03: Salary distribution histogram (10 equal-width buckets)
SELECT
    WIDTH_BUCKET(salary_usd, 0, 400000, 10) AS salary_bucket,
    MIN(salary_usd)                          AS bucket_floor,
    COUNT(*)                                 AS n_observations
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY salary_bucket
ORDER BY salary_bucket;

-- Q04: Median salary by role family (sorted highest to lowest)
SELECT
    role_family,
    COUNT(*)                                                          AS n,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0)  AS median_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY median_salary DESC;

-- Q05: Salary skew check - mean vs median gap signals right-skew (common in salary data)
SELECT
    role_family,
    ROUND(AVG(salary_usd), 0)                                          AS mean_salary,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0)  AS median_salary,
    ROUND(AVG(salary_usd) - (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS mean_minus_median
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY mean_minus_median DESC;

-- Q06: Interquartile range (IQR) by experience level - measures pay dispersion/uncertainty
SELECT
    experience_level,
    ROUND((PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p25,
    ROUND((PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p75,
    ROUND(
      (PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY salary_usd))::numeric
      - (PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0
    ) AS iqr
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE AND experience_level IS NOT NULL
GROUP BY experience_level
ORDER BY iqr DESC;

-- Q07: Count and % share of outliers by role family (data-quality lens)
SELECT
    role_family,
    COUNT(*) FILTER (WHERE is_salary_outlier)                          AS n_outliers,
    COUNT(*)                                                           AS n_total,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_salary_outlier) / COUNT(*), 2) AS pct_outliers
FROM vw_salary_enriched
GROUP BY role_family
ORDER BY pct_outliers DESC;

-- Q08: Salary band distribution (bucketed for exec dashboard KPI cards)
SELECT
    CASE
        WHEN salary_usd < 50000  THEN '<50K'
        WHEN salary_usd < 80000  THEN '50-80K'
        WHEN salary_usd < 120000 THEN '80-120K'
        WHEN salary_usd < 160000 THEN '120-160K'
        WHEN salary_usd < 200000 THEN '160-200K'
        ELSE '200K+'
    END AS salary_band,
    COUNT(*) AS n
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY salary_band
ORDER BY MIN(salary_usd);

-- Q09: Coefficient of variation by role family - which roles have the most unpredictable pay?
SELECT
    role_family,
    ROUND(STDDEV(salary_usd) / NULLIF(AVG(salary_usd), 0), 3) AS coefficient_of_variation
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY coefficient_of_variation DESC;

-- Q10: Distribution comparison - self-reported actual vs posted job-ad range
-- (measurement_type matters: posted ranges tend to differ systematically from actuals)
SELECT
    measurement_type,
    COUNT(*)                                                          AS n,
    ROUND(AVG(salary_usd), 0)                                          AS mean_salary,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0)  AS median_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY measurement_type;
