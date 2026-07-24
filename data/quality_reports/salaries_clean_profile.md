# Data Quality Report - salaries_clean
Row count: 71197

- [FAIL] (warning) **no_exact_duplicates** - 71191 duplicate rows on ['work_year']
- [PASS] (warning) **required_fields_not_null** - Null counts: {'job_title': 0, 'salary_in_usd': 0, 'experience_level': 0, 'company_location': 0}

## Column dtypes
```
work_year                  int64
experience_level             str
employment_type              str
job_title                    str
salary                     int64
salary_currency              str
salary_in_usd              int64
employee_residence           str
remote_ratio               int64
company_location             str
company_size                 str
remote_status                str
is_analyst_role             bool
is_remote_country_match     bool
salary_band                  str
dtype: object
```

## Null counts
```
work_year                  0
experience_level           0
employment_type            0
job_title                  0
salary                     0
salary_currency            0
salary_in_usd              0
employee_residence         0
remote_ratio               0
company_location           0
company_size               0
remote_status              0
is_analyst_role            0
is_remote_country_match    0
salary_band                0
dtype: int64
```