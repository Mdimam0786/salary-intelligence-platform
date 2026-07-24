-- ============================================================
-- 11_market_benchmarking_advanced.sql
-- Business theme: "How competitive is a given salary/role/country
-- against the wider market?" -- benchmarking, z-scores, IQR bounds,
-- keyword-based title premiums, and one more recursive CTE example.
--
-- Note on the keyword-based queries below: the source data has no
-- discrete "skills" column (see docs/data_dictionary.md), so anything
-- tagged has_cloud / has_ml / etc. is a TITLE-TEXT PROXY, not a real
-- skills field. I say that here again on purpose -- it is important
-- enough to repeat, not just bury in one README.
-- ============================================================

-- Q111: Salary competitiveness index -- reuses the fn_country_salary_index
-- function so the same number the Streamlit app shows also lives here
SELECT
    country,
    fn_country_salary_index(country) AS competitiveness_index
FROM (SELECT DISTINCT country FROM vw_salary_enriched) c
ORDER BY competitiveness_index DESC;

-- Q112: Percentile rank of ONE example salary against its role family
-- (calls fn_salary_percentile_rank -- same logic the salary predictor page uses)
SELECT fn_salary_percentile_rank(120000, 'Data Scientist') AS percentile_rank;

-- Q113: Z-SCORE of every salary within its role_family -- a statistics
-- way of asking "how many standard deviations from average is this row?"
-- (|z| > 3 is the usual rule-of-thumb flag for a true statistical outlier)
WITH role_stats AS (
    SELECT role_family, AVG(salary_usd) AS mean_salary, STDDEV(salary_usd) AS sd_salary
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY role_family
)
SELECT
    v.fact_id,
    v.role_family,
    v.salary_usd,
    ROUND((v.salary_usd - rs.mean_salary) / NULLIF(rs.sd_salary, 0), 2) AS z_score
FROM vw_salary_enriched v
JOIN role_stats rs ON rs.role_family = v.role_family
WHERE v.is_salary_outlier = FALSE
ORDER BY ABS((v.salary_usd - rs.mean_salary) / NULLIF(rs.sd_salary, 0)) DESC
LIMIT 25;

-- Q114: IQR OUTLIER BOUNDS per role_family -- the classic
-- Q1 - 1.5*IQR / Q3 + 1.5*IQR rule, computed directly in SQL
WITH quartiles AS (
    SELECT
        role_family,
        (PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY salary_usd))::numeric AS q1,
        (PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY salary_usd))::numeric AS q3
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY role_family
)
SELECT
    role_family,
    ROUND(q1, 0) AS q1,
    ROUND(q3, 0) AS q3,
    ROUND(q3 - q1, 0) AS iqr,
    ROUND(q1 - 1.5 * (q3 - q1), 0) AS lower_bound,
    ROUND(q3 + 1.5 * (q3 - q1), 0) AS upper_bound
FROM quartiles
ORDER BY role_family;

-- Q115: Count of rows that WOULD be flagged an outlier by the IQR rule
-- above, per role_family -- cross-checks the pipeline's own
-- is_salary_outlier flag (a simple form of statistical QA)
WITH quartiles AS (
    SELECT
        role_family,
        (PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY salary_usd))::numeric AS q1,
        (PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY salary_usd))::numeric AS q3
    FROM vw_salary_enriched
    GROUP BY role_family
)
SELECT
    v.role_family,
    COUNT(*) FILTER (
        WHERE v.salary_usd < (q.q1 - 1.5 * (q.q3 - q.q1))
           OR v.salary_usd > (q.q3 + 1.5 * (q.q3 - q.q1))
    ) AS iqr_flagged_outliers,
    COUNT(*) FILTER (WHERE v.is_salary_outlier = TRUE) AS pipeline_flagged_outliers
FROM vw_salary_enriched v
JOIN quartiles q ON q.role_family = v.role_family
GROUP BY v.role_family
ORDER BY v.role_family;

-- Q116: Cumulative distribution function (CDF) of salary -- "what % of the
-- market earns AT OR BELOW this amount", built with a window frame
SELECT
    salary_usd,
    ROUND(
      100.0 * SUM(1) OVER (ORDER BY salary_usd ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
      / COUNT(*) OVER ()
    , 1) AS cumulative_pct
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
ORDER BY salary_usd;

-- Q117: Keyword-tag title premium -- "Cloud" in the title (proxy for a
-- cloud skill) vs titles WITHOUT it, same role_family held constant
SELECT
    role_family,
    ROUND(AVG(salary_usd) FILTER (WHERE job_title_raw ILIKE '%cloud%' OR job_title_raw ILIKE '%aws%'
                                     OR job_title_raw ILIKE '%azure%' OR job_title_raw ILIKE '%gcp%'), 0) AS avg_with_cloud_keyword,
    ROUND(AVG(salary_usd) FILTER (WHERE NOT (job_title_raw ILIKE '%cloud%' OR job_title_raw ILIKE '%aws%'
                                     OR job_title_raw ILIKE '%azure%' OR job_title_raw ILIKE '%gcp%')), 0) AS avg_without_cloud_keyword
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY role_family;

-- Q118: Same idea for "Lead / Manager / Director / Head / VP" keyword tag
-- (a leadership-in-title proxy, not an org-chart field)
SELECT
    ROUND(AVG(salary_usd) FILTER (
        WHERE job_title_raw ILIKE '%lead%' OR job_title_raw ILIKE '%manager%'
           OR job_title_raw ILIKE '%director%' OR job_title_raw ILIKE '%head of%'
           OR job_title_raw ILIKE '%vp%'
    ), 0) AS avg_with_leadership_keyword,
    ROUND(AVG(salary_usd) FILTER (
        WHERE NOT (job_title_raw ILIKE '%lead%' OR job_title_raw ILIKE '%manager%'
           OR job_title_raw ILIKE '%director%' OR job_title_raw ILIKE '%head of%'
           OR job_title_raw ILIKE '%vp%')
    ), 0) AS avg_without_leadership_keyword
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE;

-- Q119: Recursive CTE #2 -- simulate a simple experience LADDER: start at
-- Entry-level median salary and step up one seniority_rank at a time,
-- multiplying by the average step-up % seen in the real data, to show how
-- a recursive CTE can project forward a fixed number of steps
WITH RECURSIVE step_pct AS (
    SELECT
        AVG(pct_change) AS avg_step_up_pct
    FROM (
        SELECT
            experience_level,
            seniority_rank,
            AVG(salary_usd) AS avg_salary,
            100.0 * (AVG(salary_usd) - LAG(AVG(salary_usd)) OVER (ORDER BY seniority_rank))
              / NULLIF(LAG(AVG(salary_usd)) OVER (ORDER BY seniority_rank), 0) AS pct_change
        FROM vw_salary_enriched
        WHERE is_salary_outlier = FALSE AND seniority_rank IS NOT NULL
        GROUP BY experience_level, seniority_rank
    ) t
    WHERE pct_change IS NOT NULL
),
ladder AS (
    SELECT
        1 AS step_number,
        (SELECT ROUND(AVG(salary_usd), 0) FROM vw_salary_enriched
         WHERE experience_level = 'Entry-level' AND is_salary_outlier = FALSE) AS projected_salary
    UNION ALL
    SELECT
        l.step_number + 1,
        ROUND(l.projected_salary * (1 + sp.avg_step_up_pct / 100.0), 0)
    FROM ladder l, step_pct sp
    WHERE l.step_number < 4
)
SELECT step_number, projected_salary FROM ladder ORDER BY step_number;

-- Q120: Market benchmark table -- for every role_family + country pair,
-- show the pair's median salary AND its % gap against that role_family's
-- GLOBAL median (the core "am I paying market rate here" HR question)
WITH role_global AS (
    SELECT role_family, (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS global_median
    FROM vw_salary_enriched WHERE is_salary_outlier = FALSE
    GROUP BY role_family
),
role_country AS (
    SELECT role_family, country,
           COUNT(*) AS n,
           (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS country_median
    FROM vw_salary_enriched WHERE is_salary_outlier = FALSE
    GROUP BY role_family, country
    HAVING COUNT(*) >= 15
)
SELECT
    rc.role_family,
    rc.country,
    rc.n,
    ROUND(rc.country_median, 0) AS country_median,
    ROUND(rg.global_median, 0) AS global_median,
    ROUND(100.0 * (rc.country_median - rg.global_median) / rg.global_median, 1) AS pct_gap_vs_global
FROM role_country rc
JOIN role_global rg ON rg.role_family = rc.role_family
ORDER BY rc.role_family, pct_gap_vs_global DESC;

-- Q121: Normality "eyeball" check -- skew signal using AVG vs MEDIAN gap
-- (if they are far apart, the distribution is skewed, not a bell curve --
-- useful business plain-language proxy for a formal normality test)
SELECT
    role_family,
    ROUND(AVG(salary_usd), 0) AS mean_salary,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary,
    ROUND(AVG(salary_usd) - (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS mean_minus_median,
    CASE
        WHEN AVG(salary_usd) - (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric > 5000 THEN 'Right-skewed (few very high earners pull the average up)'
        WHEN (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric - AVG(salary_usd) > 5000 THEN 'Left-skewed (few very low earners pull the average down)'
        ELSE 'Roughly symmetric'
    END AS shape_reading
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY ABS(AVG(salary_usd) - (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric) DESC;

-- Q122: Variance comparison between two groups (Remote vs On-site) --
-- lines up with the Levene/variance-testing section in the statistics
-- notebook, expressed here as a plain SQL variance ratio
SELECT
    VARIANCE(salary_usd) FILTER (WHERE remote_status = 'Remote')  AS variance_remote,
    VARIANCE(salary_usd) FILTER (WHERE remote_status = 'On-site') AS variance_onsite,
    ROUND(
      VARIANCE(salary_usd) FILTER (WHERE remote_status = 'Remote')
      / NULLIF(VARIANCE(salary_usd) FILTER (WHERE remote_status = 'On-site'), 0)
    , 2) AS variance_ratio
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE;

-- Q123: Confidence-interval-style output -- mean +/- 1.96 * standard error,
-- the 95% confidence interval for the mean salary of each role_family
SELECT
    role_family,
    COUNT(*) AS n,
    ROUND(AVG(salary_usd), 0) AS mean_salary,
    ROUND(AVG(salary_usd) - 1.96 * (STDDEV(salary_usd) / SQRT(COUNT(*)::numeric)), 0) AS ci_95_lower,
    ROUND(AVG(salary_usd) + 1.96 * (STDDEV(salary_usd) / SQRT(COUNT(*)::numeric)), 0) AS ci_95_upper
FROM vw_salary_enriched
WHERE is_salary_outlier = FALSE
GROUP BY role_family
ORDER BY role_family;

-- Q124: FIRST_VALUE / LAST_VALUE -- for each country, show the
-- highest-paid AND lowest-paid role_family side by side in one row
WITH role_by_country AS (
    SELECT
        country,
        role_family,
        AVG(salary_usd) AS avg_salary,
        FIRST_VALUE(role_family) OVER (PARTITION BY country ORDER BY AVG(salary_usd) DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS highest_paid_role,
        FIRST_VALUE(role_family) OVER (PARTITION BY country ORDER BY AVG(salary_usd) ASC
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS lowest_paid_role
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY country, role_family
)
SELECT DISTINCT country, highest_paid_role, lowest_paid_role
FROM role_by_country
ORDER BY country;

-- Q125: One-row-per-role MARKET SCORECARD -- combines rank, competitiveness
-- gap, and headcount trend into a single benchmarking summary table, meant
-- to be the direct source for the Power BI "Market Benchmarking" page
WITH role_summary AS (
    SELECT
        role_family,
        COUNT(*) AS n,
        ROUND(AVG(salary_usd), 0) AS avg_salary,
        ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric, 0) AS median_salary,
        RANK() OVER (ORDER BY AVG(salary_usd) DESC) AS pay_rank
    FROM vw_salary_enriched
    WHERE is_salary_outlier = FALSE
    GROUP BY role_family
),
overall AS (
    SELECT (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_usd))::numeric AS market_median
    FROM vw_salary_enriched WHERE is_salary_outlier = FALSE
)
SELECT
    rs.role_family,
    rs.n,
    rs.avg_salary,
    rs.median_salary,
    rs.pay_rank,
    ROUND(100.0 * (rs.median_salary - o.market_median) / o.market_median, 1) AS pct_vs_market
FROM role_summary rs
CROSS JOIN overall o
ORDER BY rs.pay_rank;
