# Star Schema - `salary_dw`

## Grain
**One fact row = one salary observation** - a person/role/year record from
either the ai-jobs-net global feed or a Naukri India scrape.

## Entity-Relationship Diagram

```mermaid
erDiagram
    fact_salary }o--|| dim_job_title : job_title_key
    fact_salary }o--|| dim_role_family : role_key
    fact_salary }o--|| dim_geography : geo_key
    fact_salary }o--o| dim_experience : experience_key
    fact_salary }o--|| dim_company_size : company_size_key
    fact_salary }o--|| dim_employment_type : employment_type_key
    fact_salary }o--|| dim_remote_status : remote_key
    fact_salary }o--|| dim_source : source_key
    fact_salary }o--|| dim_year : year_key
    dim_job_title }o--|| dim_role_family : role_key

    fact_salary {
        bigint fact_id PK
        bigint source_record_id
        numeric salary_usd
        numeric salary_inr
        numeric remote_ratio
        boolean is_salary_outlier
    }
    dim_role_family {
        int role_key PK
        varchar role_family
    }
    dim_job_title {
        int job_title_key PK
        varchar job_title_raw
        int role_key FK
    }
    dim_geography {
        int geo_key PK
        varchar country
        varchar city
        varchar region
    }
    dim_experience {
        int experience_key PK
        varchar experience_level
        smallint seniority_rank
    }
    dim_company_size {
        int company_size_key PK
        varchar company_size
    }
    dim_employment_type {
        int employment_type_key PK
        varchar employment_type
    }
    dim_remote_status {
        int remote_key PK
        varchar remote_status
    }
    dim_source {
        int source_key PK
        varchar data_source
        varchar measurement_type
    }
    dim_year {
        int year_key PK
        int work_year
    }
```
> Paste this into https://mermaid.live or GitHub (which renders `mermaid` code
> blocks natively in `.md` files) to view the diagram visually - useful for
> your README and your architecture slide in interviews.

## Why I used a star schema (not a snowflake, not one flat table)

- **It's faster to query.** The fact table stays narrow (just foreign-key
  integers + 4 measures), and the dimension tables are small and indexed,
  so joins stay cheap even with 71K+ fact rows.
- **Power BI is built for this shape.** Its VertiPaq engine and DAX work
  best on star schemas - a flat table would force every measure to
  re-aggregate raw text columns instead of small integer keys.
- **`dim_job_title` links to `dim_role_family` instead of being split
  further.** I could have gone full snowflake (splitting role_family into
  its own fully normalized hierarchy), but that just adds extra joins with
  no real analytical benefit at this data size, so I didn't.
- **`experience_key` is the only nullable foreign key.** 92 rows (0.1%)
  have a truly unknown experience level. Instead of inventing a fake
  "Unknown" row just to avoid a null, I left it nullable and used a LEFT
  JOIN - the standard textbook advice is to always add an "Unknown"
  dimension member, but here that would've meant giving it a meaningless
  rank value in a column that's otherwise a real ordinal scale, so I
  deliberately did it differently. Worth explaining if asked about it.

## Load order (respects FK constraints)

`dim_role_family → dim_job_title → dim_geography → dim_experience →
dim_company_size → dim_employment_type → dim_remote_status → dim_source →
dim_year → fact_salary`

This order is enforced in `src/etl/04_load_warehouse_postgres.py`.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
