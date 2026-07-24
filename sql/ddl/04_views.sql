-- ============================================================
-- 04_views.sql
-- Analytics-layer views. The enriched view is the single source that
-- Power BI, the Streamlit app, and ad-hoc SQL analysts all query --
-- avoids everyone re-writing the same 9-table join.
-- ============================================================

SET search_path TO salary_dw;

-- ---------- Master enriched view (denormalized, one row per observation) ----------
CREATE OR REPLACE VIEW vw_salary_enriched AS
SELECT
    f.fact_id,
    f.source_record_id,
    jt.job_title_raw,
    rf.role_family,
    g.country,
    g.city,
    g.region,
    e.experience_level,
    e.seniority_rank,
    cs.company_size,
    et.employment_type,
    rs.remote_status,
    f.remote_ratio,
    src.data_source,
    src.measurement_type,
    yr.work_year,
    f.salary_usd,
    f.salary_inr,
    f.is_salary_outlier
FROM fact_salary f
JOIN dim_job_title      jt  ON f.job_title_key = jt.job_title_key
JOIN dim_role_family     rf ON f.role_key = rf.role_key
JOIN dim_geography       g  ON f.geo_key = g.geo_key
LEFT JOIN dim_experience e  ON f.experience_key = e.experience_key
JOIN dim_company_size    cs ON f.company_size_key = cs.company_size_key
JOIN dim_employment_type et ON f.employment_type_key = et.employment_type_key
JOIN dim_remote_status   rs ON f.remote_key = rs.remote_key
JOIN dim_source          src ON f.source_key = src.source_key
JOIN dim_year            yr ON f.year_key = yr.year_key;

COMMENT ON VIEW vw_salary_enriched IS
'Denormalized analytical view -- primary source for BI tools and ad-hoc SQL.';

-- ---------- Country-level summary ----------
CREATE OR REPLACE VIEW vw_country_salary_summary AS
SELECT
    country,
    region,
    COUNT(*)                                            AS n_observations,
    ROUND(AVG(salary_usd), 0)                            AS avg_salary_usd,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary_usd,
    ROUND(MIN(salary_usd), 0)                            AS min_salary_usd,
    ROUND(MAX(salary_usd), 0)                            AS max_salary_usd,
    ROUND(STDDEV(salary_usd), 0)                         AS stddev_salary_usd
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY country, region;

-- ---------- Role-level summary ----------
CREATE OR REPLACE VIEW vw_role_salary_summary AS
SELECT
    role_family,
    COUNT(*)                                             AS n_observations,
    ROUND(AVG(salary_usd), 0)                             AS avg_salary_usd,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary_usd,
    ROUND(
      100.0 * AVG(salary_usd) FILTER (WHERE remote_status = 'Remote')
      / NULLIF(AVG(salary_usd) FILTER (WHERE remote_status = 'On-site'), 0) - 100, 1
    ) AS remote_premium_pct
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family;

COMMENT ON VIEW vw_role_salary_summary IS
'remote_premium_pct: how much more (or less) fully-remote roles pay vs on-site, per role family.';
