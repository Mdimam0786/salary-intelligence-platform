-- ============================================================
-- 05_geographic_intelligence.sql
-- Business theme: global + India-specific geographic market intelligence.
-- ============================================================

-- Q43: Region-level summary (headcount, avg, median salary)
SELECT
    region,
    COUNT(*)                                                          AS n,
    ROUND(AVG(salary_usd), 0)                                          AS avg_salary,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0)  AS median_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY region
ORDER BY median_salary DESC;

-- Q44: Country x role_family cross-tab of median salary (pivot-style, top 8 countries)
WITH top_countries AS (
    SELECT country FROM vw_salary_enriched GROUP BY country ORDER BY COUNT(*) DESC LIMIT 8
)
SELECT
    role_family,
    country,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE AND country IN (SELECT country FROM top_countries)
GROUP BY role_family, country
ORDER BY role_family, median_salary DESC;

-- Q45: Fastest-growing cities by observation count (YoY, min 10 obs in latest year)
WITH city_year AS (
    SELECT country, city, work_year, COUNT(*) AS n
    FROM vw_salary_enriched
    WHERE city <> 'Unspecified'
    GROUP BY country, city, work_year
),
latest_vs_prior AS (
    SELECT
        country, city, work_year, n,
        LAG(n) OVER (PARTITION BY country, city ORDER BY work_year) AS prior_n
    FROM city_year
)
SELECT
    country, city, work_year, n, prior_n,
    ROUND(100.0 * (n - prior_n) / NULLIF(prior_n, 0), 1) AS growth_pct
FROM latest_vs_prior
WHERE work_year = (SELECT MAX(work_year) FROM vw_salary_enriched) AND n >= 10
ORDER BY growth_pct DESC
LIMIT 15;

-- Q46: India vs Global comparison, by role family (side-by-side USD-equivalent)
SELECT
    role_family,
    ROUND(AVG(salary_usd) FILTER (WHERE country = 'IN'), 0)      AS india_avg_usd,
    ROUND(AVG(salary_usd) FILTER (WHERE country <> 'IN'), 0)     AS rest_of_world_avg_usd,
    ROUND(
        100.0 * AVG(salary_usd) FILTER (WHERE country = 'IN')
        / NULLIF(AVG(salary_usd) FILTER (WHERE country <> 'IN'), 0), 1
    ) AS india_pct_of_global
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY india_pct_of_global DESC;

-- Q47: India city-level breakdown (Naukri-sourced rows)
SELECT
    city,
    COUNT(*)                                                          AS n,
    ROUND(AVG(salary_inr), 0)                                          AS avg_salary_inr,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_inr))::numeric, 0)  AS median_salary_inr
FROM vw_salary_enriched
WHERE country = 'IN' AND city <> 'Unspecified'
GROUP BY city
HAVING COUNT(*) >= 15
ORDER BY median_salary_inr DESC;

-- Q48: Data source lineage breakdown for India (which scrape contributes what share)
SELECT
    data_source,
    COUNT(*)                                       AS n,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_india_rows
FROM vw_salary_enriched
WHERE country = 'IN'
GROUP BY data_source
ORDER BY n DESC;

-- Q49: Geographic Cost-Adjusted proxy - countries ranked by salary relative to region median
WITH region_med AS (
    SELECT region, (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS region_median
    FROM vw_salary_enriched WHERE is_salary_outlier = FALSE GROUP BY region
),
country_med AS (
    SELECT country, region, (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS country_median, COUNT(*) AS n
    FROM vw_salary_enriched WHERE is_salary_outlier = FALSE GROUP BY country, region HAVING COUNT(*) >= 15
)
SELECT
    c.country, c.region, ROUND(c.country_median, 0) AS country_median,
    ROUND(r.region_median, 0) AS region_median,
    ROUND(100.0 * c.country_median / r.region_median - 100, 1) AS pct_vs_region_median
FROM country_med c
JOIN region_med r ON c.region = r.region
ORDER BY pct_vs_region_median DESC;

-- Q50: Remote-work country match check - is the employee's country the same as company's implied country
-- (using is_remote_country_match logic reconstructed via remote_status = 'Remote' rows)
SELECT
    country,
    COUNT(*) FILTER (WHERE remote_status = 'Remote') AS n_remote,
    COUNT(*)                                          AS n_total,
    ROUND(100.0 * COUNT(*) FILTER (WHERE remote_status = 'Remote') / COUNT(*), 1) AS pct_remote
FROM vw_salary_enriched
GROUP BY country
HAVING COUNT(*) >= 30
ORDER BY pct_remote DESC;

-- Q51: Number of distinct role families available per country (market diversity/opportunity)
SELECT
    country,
    COUNT(DISTINCT role_family) AS n_distinct_roles,
    COUNT(*)                    AS n_observations
FROM vw_salary_enriched
GROUP BY country
HAVING COUNT(*) >= 30
ORDER BY n_distinct_roles DESC;

-- Q52: Salary range width (max-min) by country - pay equality/inequality proxy
SELECT
    country,
    ROUND(MAX(salary_usd) - MIN(salary_usd), 0) AS salary_range_usd,
    ROUND(MAX(salary_usd), 0)                    AS max_salary,
    ROUND(MIN(salary_usd), 0)                    AS min_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY country
HAVING COUNT(*) >= 30
ORDER BY salary_range_usd DESC;

-- Q53: Top role family per region (single winner per region, using DISTINCT ON pattern)
SELECT DISTINCT ON (region)
    region, role_family, ROUND(AVG(salary_usd), 0) AS avg_salary
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY region, role_family
ORDER BY region, avg_salary DESC;

-- Q54: Geographic Market Opportunity Index - combines headcount share + salary competitiveness
WITH country_stats AS (
    SELECT
        country,
        COUNT(*) AS n,
        AVG(salary_usd) AS avg_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY country
    HAVING COUNT(*) >= 20
)
SELECT
    country,
    ROUND(100.0 * n / SUM(n) OVER (), 2)                                             AS headcount_share_pct,
    ROUND(100.0 * avg_salary / (SELECT AVG(salary_usd) FROM vw_salary_enriched WHERE is_salary_outlier=FALSE), 1) AS salary_index,
    ROUND(
        (100.0 * n / SUM(n) OVER ()) * 0.4
        + (100.0 * avg_salary / (SELECT AVG(salary_usd) FROM vw_salary_enriched WHERE is_salary_outlier=FALSE)) * 0.6
    , 1) AS market_opportunity_index
FROM country_stats
ORDER BY market_opportunity_index DESC;
