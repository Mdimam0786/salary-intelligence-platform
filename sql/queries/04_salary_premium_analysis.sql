-- ============================================================
-- 04_salary_premium_analysis.sql
-- Business theme: "How much MORE does X pay vs Y, holding role constant?"
-- Note on scope: the source data has no explicit skills/tech-stack column,
-- only job_title_raw and role_family. "Skill premium" below is therefore
-- computed at the role_family / job_title level, which is the most granular
-- true signal in this data. A future NLP skill-extraction step (Phase 5,
-- feature engineering) can tag skills out of job_title_raw for finer-grained
-- skill-level premiums -- flagged here rather than faked with invented data.
-- ============================================================

-- Q31: Remote work salary premium overall
SELECT
    remote_status,
    COUNT(*)                  AS n,
    ROUND(AVG(salary_usd), 0) AS avg_salary,
    ROUND(100.0 * AVG(salary_usd) / NULLIF(
        (SELECT AVG(salary_usd) FROM vw_salary_enriched WHERE remote_status = 'On-site' AND is_salary_outlier = FALSE), 0
    ) - 100, 1) AS pct_premium_vs_onsite
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY remote_status;

-- Q32: Remote premium BY role family (remote pays more for some roles, less for others)
SELECT
    role_family,
    ROUND(AVG(salary_usd) FILTER (WHERE remote_status = 'Remote'), 0)  AS avg_remote_salary,
    ROUND(AVG(salary_usd) FILTER (WHERE remote_status = 'On-site'), 0) AS avg_onsite_salary,
    ROUND(
        100.0 * AVG(salary_usd) FILTER (WHERE remote_status = 'Remote')
        / NULLIF(AVG(salary_usd) FILTER (WHERE remote_status = 'On-site'), 0) - 100, 1
    ) AS remote_premium_pct
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY remote_premium_pct DESC;

-- Q33: Experience-level salary premium (step-up from each level to the next)
WITH exp_avg AS (
    SELECT experience_level, seniority_rank, AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE AND experience_level IS NOT NULL
    GROUP BY experience_level, seniority_rank
)
SELECT
    experience_level, seniority_rank, ROUND(avg_salary, 0) AS avg_salary,
    ROUND(avg_salary - LAG(avg_salary) OVER (ORDER BY seniority_rank), 0) AS step_up_usd,
    ROUND(100.0 * (avg_salary - LAG(avg_salary) OVER (ORDER BY seniority_rank))
          / NULLIF(LAG(avg_salary) OVER (ORDER BY seniority_rank), 0), 1) AS step_up_pct
FROM exp_avg
ORDER BY seniority_rank;

-- Q34: Company-size salary premium by role family
SELECT
    role_family,
    ROUND(AVG(salary_usd) FILTER (WHERE company_size = 'Large'), 0)  AS avg_large_co,
    ROUND(AVG(salary_usd) FILTER (WHERE company_size = 'Medium'), 0) AS avg_medium_co,
    ROUND(AVG(salary_usd) FILTER (WHERE company_size = 'Small'), 0)  AS avg_small_co
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family;

-- Q35: Employment-type premium (contract vs full-time vs freelance)
SELECT
    employment_type,
    COUNT(*)                  AS n,
    ROUND(AVG(salary_usd), 0) AS avg_salary,
    RANK() OVER (ORDER BY AVG(salary_usd) DESC) AS rnk
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY employment_type;

-- Q36: "Skill premium" proxy - top 15 job titles with highest average salary (min 20 obs)
SELECT
    job_title_raw,
    role_family,
    COUNT(*)                  AS n,
    ROUND(AVG(salary_usd), 0) AS avg_salary,
    ROUND(100.0 * AVG(salary_usd) / (SELECT AVG(salary_usd) FROM vw_salary_enriched WHERE is_salary_outlier = FALSE) - 100, 1) AS pct_above_market_avg
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY job_title_raw, role_family
HAVING COUNT(*) >= 20
ORDER BY avg_salary DESC
LIMIT 15;

-- Q37: Bottom 15 job titles by average salary (min 20 obs) - "lowest-value" titles today
SELECT
    job_title_raw,
    role_family,
    COUNT(*)                  AS n,
    ROUND(AVG(salary_usd), 0) AS avg_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY job_title_raw, role_family
HAVING COUNT(*) >= 20
ORDER BY avg_salary ASC
LIMIT 15;

-- Q38: Combined premium stack - experience x remote, showing compounding effects
SELECT
    experience_level,
    remote_status,
    COUNT(*)                  AS n,
    ROUND(AVG(salary_usd), 0) AS avg_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE AND experience_level IS NOT NULL
GROUP BY experience_level, remote_status
ORDER BY experience_level, avg_salary DESC;

-- Q39: Leadership premium - Data/Analytics Leadership vs individual-contributor roles
SELECT
    CASE WHEN role_family = 'Data/Analytics Leadership' THEN 'Leadership' ELSE 'Individual Contributor' END AS track,
    COUNT(*)                  AS n,
    ROUND(AVG(salary_usd), 0) AS avg_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY track;

-- Q40: India-specific role premium (which data roles pay best within India specifically)
SELECT
    role_family,
    COUNT(*)                                                          AS n,
    ROUND(AVG(salary_inr), 0)                                          AS avg_salary_inr,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_inr))::numeric, 0)  AS median_salary_inr
FROM vw_salary_enriched
WHERE country = 'IN' AND is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY median_salary_inr DESC;

-- Q41: Market Competitiveness Index - role's median salary as a % of the overall market median
SELECT
    role_family,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS role_median,
    ROUND(100.0 * (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric
        / (SELECT (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric
           FROM vw_salary_enriched WHERE is_salary_outlier = FALSE), 1) AS market_competitiveness_index
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY market_competitiveness_index DESC;

-- Q42: Salary Premium Index per country - normalized 0-100 scale across all countries (min 20 obs)
WITH country_med AS (
    SELECT country, (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS med
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY country
    HAVING COUNT(*) >= 20
)
SELECT
    country, ROUND(med, 0) AS median_salary,
    ROUND(100.0 * (med - MIN(med) OVER ()) / NULLIF(MAX(med) OVER () - MIN(med) OVER (), 0), 1) AS salary_premium_index_0_100
FROM country_med
ORDER BY salary_premium_index_0_100 DESC;
