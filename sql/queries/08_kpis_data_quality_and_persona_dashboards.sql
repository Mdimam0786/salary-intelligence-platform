-- ============================================================
-- 08_kpis_data_quality_and_persona_dashboards.sql
-- Business theme: composite executive KPIs, the Data Quality dashboard
-- page (page #14 in the Power BI report), and the two persona
-- dashboards (Recruiter, Job Seeker).
-- ============================================================

SET search_path TO salary_dw;

-- Q73: Market Health Index -- single composite KPI card for the Executive
-- Overview page. Blends (a) YoY headcount growth, (b) YoY salary growth,
-- (c) remote adoption, into one 0-100 score. Weights are a documented,
-- adjustable business assumption (not a statistical derivation).
WITH yearly AS (
    SELECT
        work_year,
        COUNT(*) AS n,
        AVG(salary_usd) FILTER (WHERE is_salary_outlier = FALSE) AS avg_salary,
        100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*) AS pct_remote
    FROM vw_salary_enriched
    GROUP BY work_year
),
growth AS (
    SELECT
        work_year,
        100.0 * (n - LAG(n) OVER (ORDER BY work_year)) / NULLIF(LAG(n) OVER (ORDER BY work_year), 0) AS headcount_growth_pct,
        100.0 * (avg_salary - LAG(avg_salary) OVER (ORDER BY work_year)) / NULLIF(LAG(avg_salary) OVER (ORDER BY work_year), 0) AS salary_growth_pct,
        pct_remote
    FROM yearly
)
SELECT
    work_year,
    ROUND(headcount_growth_pct, 1) AS headcount_growth_pct,
    ROUND(salary_growth_pct, 1)    AS salary_growth_pct,
    ROUND(pct_remote, 1)           AS pct_remote,
    ROUND(
        GREATEST(LEAST(COALESCE(headcount_growth_pct, 0), 50), -50) * 0.4
      + GREATEST(LEAST(COALESCE(salary_growth_pct, 0), 50), -50)   * 0.4
      + pct_remote * 0.2
    , 1) AS market_health_index
FROM growth
ORDER BY work_year;

-- Q74: Data Quality Dashboard -- row counts, outlier %, and null-risk fields by source
-- (mirrors what Phase 1's validation.py produces, but query-able live in BI)
SELECT
    data_source,
    COUNT(*)                                                    AS n_rows,
    COUNT(*) FILTER (WHERE is_salary_outlier)                   AS n_outliers,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_salary_outlier) / COUNT(*), 2) AS pct_outliers,
    COUNT(*) FILTER (WHERE experience_level IS NULL)            AS n_missing_experience,
    MIN(work_year)                                              AS earliest_year,
    MAX(work_year)                                              AS latest_year
FROM vw_salary_enriched
GROUP BY data_source
ORDER BY n_rows DESC;

-- Q75: Data Quality Dashboard -- measurement_type mix over time (are we relying more
-- on posted ranges or actuals as new data comes in? matters for trust in the numbers)
SELECT
    work_year,
    measurement_type,
    COUNT(*) AS n,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY work_year), 1) AS pct_within_year
FROM vw_salary_enriched
GROUP BY work_year, measurement_type
ORDER BY work_year, measurement_type;

-- Q76: Recruiter Dashboard -- salary benchmark to quote a candidate for a given
-- role + country + experience level (the exact query behind "benchmark this offer")
SELECT
    role_family, country, experience_level,
    COUNT(*) AS n_comparable,
    ROUND((PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p25_offer_floor,
    ROUND((PERCENTILE_CONT(0.5)  WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p50_market_rate,
    ROUND((PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p75_competitive_offer
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
  AND role_family = 'Data Scientist' AND country = 'US' AND experience_level = 'Senior'
GROUP BY role_family, country, experience_level;
-- Parameterize role_family/country/experience_level as report-level filters in
-- Power BI / the Streamlit recruiter view rather than hardcoding, as done here for illustration.

-- Q77: Job Seeker Dashboard -- "what's my market value" self-benchmark, plus how
-- much more remote or a bigger company would likely pay, all else equal
SELECT
    'Data Analyst'::varchar AS role_family,
    ROUND(AVG(salary_usd) FILTER (WHERE experience_level = 'Mid-level'), 0) AS your_level_avg_salary,
    ROUND(AVG(salary_usd) FILTER (WHERE experience_level = 'Mid-level' AND remote_status = 'Remote'), 0) AS if_remote_avg_salary,
    ROUND(AVG(salary_usd) FILTER (WHERE experience_level = 'Mid-level' AND company_size = 'Large'), 0) AS if_large_company_avg_salary,
    ROUND(AVG(salary_usd) FILTER (WHERE experience_level = 'Senior'), 0) AS next_level_avg_salary
FROM vw_salary_enriched
WHERE role_family = 'Data Analyst' AND is_salary_outlier = FALSE;

-- Q78: Market Opportunity Index -- role families with BOTH above-median salary
-- growth AND above-median headcount growth in the latest year (a "good time to
-- move into this role" signal)
WITH latest_two_years AS (
    SELECT DISTINCT work_year FROM vw_salary_enriched ORDER BY work_year DESC LIMIT 2
),
stats AS (
    SELECT
        role_family, work_year,
        COUNT(*) AS n,
        AVG(salary_usd) FILTER (WHERE is_salary_outlier = FALSE) AS avg_salary
    FROM vw_salary_enriched
    WHERE work_year IN (SELECT work_year FROM latest_two_years)
    GROUP BY role_family, work_year
),
growth AS (
    SELECT
        role_family,
        100.0 * (n - LAG(n) OVER (PARTITION BY role_family ORDER BY work_year)) / NULLIF(LAG(n) OVER (PARTITION BY role_family ORDER BY work_year), 0) AS headcount_growth_pct,
        100.0 * (avg_salary - LAG(avg_salary) OVER (PARTITION BY role_family ORDER BY work_year)) / NULLIF(LAG(avg_salary) OVER (PARTITION BY role_family ORDER BY work_year), 0) AS salary_growth_pct
    FROM stats
)
SELECT role_family, ROUND(headcount_growth_pct, 1) AS headcount_growth_pct, ROUND(salary_growth_pct, 1) AS salary_growth_pct
FROM growth
WHERE headcount_growth_pct > (SELECT (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY headcount_growth_pct))::numeric FROM growth)
  AND salary_growth_pct > (SELECT (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_growth_pct))::numeric FROM growth)
ORDER BY salary_growth_pct DESC;

-- Q79: Role Saturation cross-check for Data Quality page -- role families with
-- fewer than 30 observations (too small to trust in dashboards; flag for the
-- "Data Quality Dashboard" low-sample-size warning banner)
SELECT role_family, COUNT(*) AS n
FROM vw_salary_enriched
GROUP BY role_family
HAVING COUNT(*) < 30
ORDER BY n;

-- Q80: Freshness check -- days since the most recent work_year record was loaded
-- (loaded_at is stamped by the warehouse loader at COPY time)
SELECT
    MAX(work_year) AS latest_data_year,
    MAX(f.loaded_at) AS last_loaded_at,
    now() - MAX(f.loaded_at) AS time_since_last_load
FROM fact_salary f;
