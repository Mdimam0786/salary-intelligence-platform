-- ============================================================
-- 01_create_schema_and_dims.sql
-- Salary Intelligence Platform
-- Star schema: dimension table definitions
-- ============================================================

CREATE SCHEMA IF NOT EXISTS salary_dw;
SET search_path TO salary_dw;

-- ---------- dim_role_family ----------
CREATE TABLE IF NOT EXISTS dim_role_family (
    role_key        INTEGER PRIMARY KEY,
    role_family     VARCHAR(64) NOT NULL UNIQUE
);
COMMENT ON TABLE dim_role_family IS 'Standardized role groupings (Data Scientist, Data Engineer, etc.)';

-- ---------- dim_job_title ----------
CREATE TABLE IF NOT EXISTS dim_job_title (
    job_title_key   INTEGER PRIMARY KEY,
    job_title_raw   VARCHAR(256) NOT NULL,
    role_key        INTEGER NOT NULL REFERENCES dim_role_family(role_key)
);
COMMENT ON TABLE dim_job_title IS 'Raw job titles, bridged to a standardized role family';

-- ---------- dim_geography ----------
CREATE TABLE IF NOT EXISTS dim_geography (
    geo_key         INTEGER PRIMARY KEY,
    country         VARCHAR(8) NOT NULL,
    city            VARCHAR(128) NOT NULL,
    region          VARCHAR(32) NOT NULL
);
COMMENT ON TABLE dim_geography IS 'Country/city with a derived business region grouping';

-- ---------- dim_experience ----------
CREATE TABLE IF NOT EXISTS dim_experience (
    experience_key   INTEGER PRIMARY KEY,
    experience_level VARCHAR(32) NOT NULL UNIQUE,
    seniority_rank   SMALLINT NOT NULL
);
COMMENT ON TABLE dim_experience IS 'Entry-level=1 ... Executive=4, ordered for trend analysis';

-- ---------- dim_company_size ----------
CREATE TABLE IF NOT EXISTS dim_company_size (
    company_size_key INTEGER PRIMARY KEY,
    company_size     VARCHAR(16) NOT NULL UNIQUE
);

-- ---------- dim_employment_type ----------
CREATE TABLE IF NOT EXISTS dim_employment_type (
    employment_type_key INTEGER PRIMARY KEY,
    employment_type      VARCHAR(16) NOT NULL UNIQUE
);

-- ---------- dim_remote_status ----------
CREATE TABLE IF NOT EXISTS dim_remote_status (
    remote_key      INTEGER PRIMARY KEY,
    remote_status   VARCHAR(16) NOT NULL UNIQUE
);

-- ---------- dim_source ----------
CREATE TABLE IF NOT EXISTS dim_source (
    source_key       INTEGER PRIMARY KEY,
    data_source      VARCHAR(64) NOT NULL,
    measurement_type VARCHAR(32) NOT NULL
);
COMMENT ON TABLE dim_source IS 'Lineage: which scrape/system produced the row, and whether it is a self-reported actual salary or a posted job-ad range';

-- ---------- dim_year ----------
CREATE TABLE IF NOT EXISTS dim_year (
    year_key    INTEGER PRIMARY KEY,
    work_year   INTEGER NOT NULL UNIQUE
);
