-- ============================================================
-- 06_remote_work_intelligence.sql
-- Business theme: how remote work adoption and its salary effect evolve.
-- ============================================================

-- Q55: Remote Adoption Index by role family (share of remote observations, most recent year)
SELECT
    role_family,
    COUNT(*) FILTER (WHERE remote_status = 'Remote')                              AS n_remote,
    COUNT(*)                                                                       AS n_total,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*), 1)  AS remote_adoption_index
FROM vw_salary_enriched
WHERE work_year = (SELECT MAX(work_year) FROM vw_salary_enriched)
GROUP BY role_family
ORDER BY remote_adoption_index DESC;

-- Q56: Remote adoption trend over all years, overall market (already in file 03 Q30, here by region)
SELECT
    region, work_year,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*), 1) AS pct_remote
FROM vw_salary_enriched
GROUP BY region, work_year
ORDER BY region, work_year;

-- Q57: Hybrid work prevalence by company size
SELECT
    company_size,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Hybrid') / COUNT(*), 1) AS pct_hybrid,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*), 1) AS pct_remote,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'On-site') / COUNT(*), 1) AS pct_onsite
FROM vw_salary_enriched
WHERE company_size <> 'Unknown'
GROUP BY company_size;

-- Q58: Remote salary premium trend over time (is the remote premium growing or shrinking?)
WITH yearly_remote AS (
    SELECT
        work_year,
        AVG(salary_usd) FILTER (WHERE remote_status = 'Remote')  AS avg_remote,
        AVG(salary_usd) FILTER (WHERE remote_status = 'On-site') AS avg_onsite
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY work_year
)
SELECT
    work_year,
    ROUND(avg_remote, 0)  AS avg_remote_salary,
    ROUND(avg_onsite, 0)  AS avg_onsite_salary,
    ROUND(100.0 * avg_remote / NULLIF(avg_onsite, 0) - 100, 1) AS remote_premium_pct
FROM yearly_remote
ORDER BY work_year;

-- Q59: Countries with the highest remote adoption (min 30 obs)
SELECT
    country,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*), 1) AS pct_remote,
    COUNT(*) AS n
FROM vw_salary_enriched
GROUP BY country
HAVING COUNT(*) >= 30
ORDER BY pct_remote DESC
LIMIT 15;

-- Q60: Experience level x remote status matrix (does seniority correlate with remote access?)
SELECT
    experience_level,
    remote_status,
    COUNT(*) AS n,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY experience_level), 1) AS pct_within_level
FROM vw_salary_enriched
WHERE experience_level IS NOT NULL
GROUP BY experience_level, remote_status
ORDER BY experience_level, pct_within_level DESC;

-- Q61: Remote Adoption Index - single overall KPI value for the executive dashboard card
SELECT
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*), 1) AS remote_adoption_index_pct
FROM vw_salary_enriched
WHERE work_year = (SELECT MAX(work_year) FROM vw_salary_enriched);

-- Q62: Role families where remote status is NOT correlated with a pay cut (remote-friendly roles)
SELECT
    role_family,
    ROUND(
        AVG(salary_usd) FILTER (WHERE remote_status = 'Remote')
        - AVG(salary_usd) FILTER (WHERE remote_status = 'On-site'), 0
    ) AS remote_minus_onsite_usd
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
HAVING AVG(salary_usd) FILTER (WHERE remote_status = 'Remote')
     >= AVG(salary_usd) FILTER (WHERE remote_status = 'On-site')
ORDER BY remote_minus_onsite_usd DESC;
