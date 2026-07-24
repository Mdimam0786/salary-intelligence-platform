-- ============================================================
-- 02_create_fact_table.sql
-- Fact table: one row = one salary observation
-- ============================================================

SET search_path TO salary_dw;

CREATE TABLE IF NOT EXISTS fact_salary (
    fact_id              BIGINT PRIMARY KEY,
    source_record_id     BIGINT NOT NULL,
    job_title_key        INTEGER NOT NULL REFERENCES dim_job_title(job_title_key),
    role_key             INTEGER NOT NULL REFERENCES dim_role_family(role_key),
    geo_key              INTEGER NOT NULL REFERENCES dim_geography(geo_key),
    experience_key        INTEGER REFERENCES dim_experience(experience_key), -- nullable: 92 rows have unknown experience
    company_size_key     INTEGER NOT NULL REFERENCES dim_company_size(company_size_key),
    employment_type_key  INTEGER NOT NULL REFERENCES dim_employment_type(employment_type_key),
    remote_key           INTEGER NOT NULL REFERENCES dim_remote_status(remote_key),
    source_key           INTEGER NOT NULL REFERENCES dim_source(source_key),
    year_key             INTEGER NOT NULL REFERENCES dim_year(year_key),
    salary_usd           NUMERIC(12, 2) NOT NULL CHECK (salary_usd > 0),
    salary_inr           NUMERIC(14, 2),
    remote_ratio         NUMERIC(5, 1) NOT NULL DEFAULT -1,
    is_salary_outlier    BOOLEAN NOT NULL DEFAULT FALSE,
    loaded_at            TIMESTAMP NOT NULL DEFAULT now()
);

COMMENT ON TABLE fact_salary IS
'Grain: one row per salary observation. Measures: salary_usd (primary),
salary_inr. is_salary_outlier flags (not filters) 1st/99th percentile
extremes so BI reports can toggle inclusion.';
