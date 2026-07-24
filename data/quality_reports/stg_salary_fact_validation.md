# Data Quality Report - stg_salary_fact
Row count: 71531

- [PASS] (critical) **no_negative_salary** - 0 rows with negative salary_usd
- [PASS] (warning) **salary_within_plausible_range** - 0 rows outside [1000, 1500000] salary_usd - flagged as outliers, not dropped
- [PASS] (warning) **required_fields_not_null** - Null counts: {'job_title_raw': 0, 'role_family': 0, 'country': 0, 'salary_usd': 0}
- [PASS] (warning) **valid_categorical_remote_status** - All values in allowed set