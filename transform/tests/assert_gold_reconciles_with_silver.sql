-- Fails if reshaping into the star schema gained or lost rows. Each gold table must hold
-- exactly what its silver source holds (dim_company: one extra row, the unknown member).
select 'fact_job_ad' as gold_table, (select count(*) from {{ ref('fact_job_ad') }}) as gold_rows,
       (select count(*) from {{ ref('stg_job_ads') }}) as silver_rows
union all
select 'fact_tender_award', (select count(*) from {{ ref('fact_tender_award') }}),
       (select count(*) from {{ ref('int_tender_awards') }})
union all
select 'fact_label', (select count(*) from {{ ref('fact_label') }}),
       (select count(*) from {{ ref('stg_labels') }})
union all
select 'bridge_job_ad_term', (select count(*) from {{ ref('bridge_job_ad_term') }}),
       (select count(*) from {{ ref('bridge_ad_term') }})
union all
select 'dim_company', (select count(*) from {{ ref('dim_company') }}),
       (select count(*) + 1 from {{ ref('int_companies') }})
except
select gold_table, silver_rows, silver_rows from (
    select 'fact_job_ad' as gold_table, (select count(*) from {{ ref('stg_job_ads') }}) as silver_rows
    union all select 'fact_tender_award', (select count(*) from {{ ref('int_tender_awards') }})
    union all select 'fact_label', (select count(*) from {{ ref('stg_labels') }})
    union all select 'bridge_job_ad_term', (select count(*) from {{ ref('bridge_ad_term') }})
    union all select 'dim_company', (select count(*) + 1 from {{ ref('int_companies') }})
)
