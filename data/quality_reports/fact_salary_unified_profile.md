# Data Quality Report - fact_salary_unified
Row count: 77746

- [PASS] (warning) **no_exact_duplicates** - 0 duplicate rows on ['record_id']
- [FAIL] (critical) **required_fields_not_null** - Null counts: {'job_title_raw': 34, 'country': 0, 'salary_usd': 0, 'experience_level': 0}

## Column dtypes
```
record_id             int64
job_title_raw           str
role_family             str
country                 str
city                    str
experience_level        str
work_year           float64
salary_usd          float64
salary_inr          float64
remote_ratio        float64
company_size            str
employment_type         str
data_source             str
measurement_type        str
dtype: object
```

## Null counts
```
record_id              0
job_title_raw         34
role_family            0
country                0
city                   0
experience_level       0
work_year            142
salary_usd             0
salary_inr             0
remote_ratio        6711
company_size        6711
employment_type        0
data_source            0
measurement_type       0
dtype: int64
```