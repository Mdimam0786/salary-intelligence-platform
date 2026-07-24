-- ============================================================
-- 05_materialized_views.sql
-- Pre-aggregated materialized view for the Power BI / Streamlit dashboards.
-- Rationale: role x region x year x experience salary stats are queried on
-- almost every dashboard page. Materializing avoids recomputing percentiles
-- over 71K rows on every slicer click. Conceptually "incrementally refreshed"
-- nightly in production (see docs/deployment_guide.md, Phase 8).
-- ============================================================

SET search_path TO salary_dw;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_role_region_year_stats AS
SELECT
    role_family,
    region,
    work_year,
    experience_level,
    COUNT(*)                                                          AS n_observations,
    ROUND(AVG(salary_usd), 0)                                          AS avg_salary_usd,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0)  AS median_salary_usd,
    ROUND((PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p25_salary_usd,
    ROUND((PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS p75_salary_usd,
    ROUND((PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0)  AS p90_salary_usd
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family, region, work_year, experience_level
WITH NO DATA;

-- Unique index required for REFRESH MATERIALIZED VIEW CONCURRENTLY
CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_role_region_year_stats_key
    ON mv_role_region_year_stats (role_family, region, work_year, experience_level);

-- First population (must run once after creation, since WITH NO DATA was used)
REFRESH MATERIALIZED VIEW mv_role_region_year_stats;
