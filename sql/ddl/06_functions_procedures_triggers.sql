-- ============================================================
-- 06_functions_procedures_triggers.sql
-- ============================================================

SET search_path TO salary_dw;

-- ------------------------------------------------------------
-- FUNCTION: fn_salary_percentile_rank
-- Business use: "Where does my salary rank against others in the same
-- role family?" -- powers the Streamlit salary predictor's "you are in
-- the Nth percentile" output and the Career Intelligence dashboard page.
-- ------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_salary_percentile_rank(
    p_salary NUMERIC,
    p_role_family VARCHAR
) RETURNS NUMERIC AS $$
    SELECT ROUND(
        100.0 * COUNT(*) FILTER (WHERE salary_usd <= p_salary) / NULLIF(COUNT(*), 0)
    , 1)
    FROM vw_salary_enriched
    WHERE role_family = p_role_family AND is_salary_outlier = FALSE;
$$ LANGUAGE sql STABLE SET search_path = salary_dw, public;
-- The SET search_path clause above is the actual fix for a real bug I hit:
-- SET search_path TO salary_dw; at the top of this file only affects the
-- SESSION that ran this CREATE statement (e.g. the psql session doing the
-- initial DDL load). A brand new connection later -- a fresh psql session,
-- Power BI, or Streamlit's psycopg2 connection -- does NOT inherit that,
-- and its search_path defaults back to "public", so an unqualified
-- reference like "vw_salary_enriched" inside the function body fails with
-- "relation does not exist". Pinning search_path directly on the function
-- itself makes it work correctly no matter which session or tool calls it
-- -- this is the standard, documented Postgres fix for this exact problem,
-- not a workaround.

COMMENT ON FUNCTION fn_salary_percentile_rank IS
'Returns the percentile (0-100) that p_salary would rank at within p_role_family.';

-- ------------------------------------------------------------
-- FUNCTION: fn_country_salary_index
-- Business use: normalizes a country''s median salary against the global
-- median -- the basis for the "Salary Competitiveness Score" KPI.
-- ------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_country_salary_index(p_country VARCHAR)
RETURNS NUMERIC AS $$
    SELECT ROUND(
        100.0 * (SELECT median_salary_usd FROM vw_country_salary_summary WHERE country = p_country)
        / (SELECT (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric
           FROM vw_salary_enriched WHERE is_salary_outlier = FALSE)
    , 1);
$$ LANGUAGE sql STABLE SET search_path = salary_dw, public;

-- ------------------------------------------------------------
-- PROCEDURE: sp_refresh_dashboard_data
-- Business use: single call to refresh all materialized views ahead of a
-- scheduled BI refresh (conceptually run nightly via cron/pg_cron).
-- ------------------------------------------------------------
CREATE OR REPLACE PROCEDURE sp_refresh_dashboard_data()
LANGUAGE plpgsql
SET search_path = salary_dw, public
AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_role_region_year_stats;
    RAISE NOTICE 'mv_role_region_year_stats refreshed at %', now();
END;
$$;

-- ------------------------------------------------------------
-- AUDIT TABLE + TRIGGER: track any manual correction to fact_salary
-- Business use: enterprise data governance -- every hand-edit to a fact
-- row (e.g. an analyst correcting a bad scrape) must be traceable.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_fact_salary_changes (
    audit_id     BIGSERIAL PRIMARY KEY,
    fact_id      BIGINT NOT NULL,
    changed_at   TIMESTAMP NOT NULL DEFAULT now(),
    operation    VARCHAR(10) NOT NULL,
    old_salary_usd NUMERIC(12,2),
    new_salary_usd NUMERIC(12,2),
    db_user      VARCHAR(64) NOT NULL DEFAULT current_user
);

CREATE OR REPLACE FUNCTION trg_fn_audit_fact_salary()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'UPDATE') THEN
        INSERT INTO audit_fact_salary_changes(fact_id, operation, old_salary_usd, new_salary_usd)
        VALUES (OLD.fact_id, 'UPDATE', OLD.salary_usd, NEW.salary_usd);
    ELSIF (TG_OP = 'DELETE') THEN
        INSERT INTO audit_fact_salary_changes(fact_id, operation, old_salary_usd, new_salary_usd)
        VALUES (OLD.fact_id, 'DELETE', OLD.salary_usd, NULL);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SET search_path = salary_dw, public;

DROP TRIGGER IF EXISTS trg_audit_fact_salary ON fact_salary;
CREATE TRIGGER trg_audit_fact_salary
    AFTER UPDATE OR DELETE ON fact_salary
    FOR EACH ROW EXECUTE FUNCTION trg_fn_audit_fact_salary();
