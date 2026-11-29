-- Gold dimension: one row per calendar day, from the first GeBIZ award (April 2021) to the
-- latest date in any fact. Every fact date points here, so charts can group by week, month
-- or quarter without date arithmetic, and days with no ads still appear as zero.

with

bounds as (
    select
        least(
            (select min(award_date) from {{ ref('int_tender_awards') }}),
            (select min(posted_date) from {{ ref('stg_job_ads') }})
        )                                                     as first_day,
        greatest(
            (select max(award_date) from {{ ref('int_tender_awards') }}),
            (select max(posted_date) from {{ ref('stg_job_ads') }}),
            current_date
        )                                                     as last_day
),

days as (
    select cast(range as date) as date_key
    from bounds, range(first_day, last_day + interval 1 day, interval 1 day)
)

select
    date_key,
    year(date_key)                                            as year,
    quarter(date_key)                                         as quarter,
    month(date_key)                                           as month_number,
    strftime(date_key, '%B')                                  as month_name,
    strftime(date_key, '%Y-%m')                               as year_month,
    weekofyear(date_key)                                      as iso_week,
    cast(date_trunc('week', date_key) as date)                as week_start,   -- the Monday
    strftime(date_key, '%A')                                  as weekday_name,
    dayofweek(date_key) in (0, 6)                             as is_weekend,
    -- Singapore's government financial year runs April to March: FY2025 = Apr 2025 to Mar 2026
    case when month(date_key) >= 4 then year(date_key) else year(date_key) - 1 end
                                                              as gov_financial_year
from days
