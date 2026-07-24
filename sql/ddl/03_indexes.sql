-- ============================================================
-- 03_indexes.sql
-- Indexes chosen based on expected query patterns from the 75+
-- analytical SQL library (Phase 3): filters/group-bys on role, geography,
-- experience, year, and remote status are the most common access paths.
-- ============================================================

SET search_path TO salary_dw;

-- Foreign key lookups (Postgres does NOT auto-index FK columns)
CREATE INDEX IF NOT EXISTS idx_fact_salary_job_title   ON fact_salary(job_title_key);
CREATE INDEX IF NOT EXISTS idx_fact_salary_role         ON fact_salary(role_key);
CREATE INDEX IF NOT EXISTS idx_fact_salary_geo          ON fact_salary(geo_key);
CREATE INDEX IF NOT EXISTS idx_fact_salary_experience   ON fact_salary(experience_key);
CREATE INDEX IF NOT EXISTS idx_fact_salary_year         ON fact_salary(year_key);
CREATE INDEX IF NOT EXISTS idx_fact_salary_remote       ON fact_salary(remote_key);
CREATE INDEX IF NOT EXISTS idx_fact_salary_source       ON fact_salary(source_key);

-- Composite index for the most common BI slice: role x geography x year
CREATE INDEX IF NOT EXISTS idx_fact_salary_role_geo_year
    ON fact_salary(role_key, geo_key, year_key);

-- Partial index: most dashboards exclude outliers by default
CREATE INDEX IF NOT EXISTS idx_fact_salary_non_outlier
    ON fact_salary(salary_usd) WHERE is_salary_outlier = FALSE;

-- Dimension lookups by natural key (used heavily by the ETL upsert logic)
CREATE INDEX IF NOT EXISTS idx_dim_geography_country ON dim_geography(country);
CREATE INDEX IF NOT EXISTS idx_dim_job_title_role     ON dim_job_title(role_key);
