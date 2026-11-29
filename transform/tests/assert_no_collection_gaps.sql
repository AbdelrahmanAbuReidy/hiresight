-- Warns if any calendar day between the first and last collection has no files, unless it
-- is an acknowledged incident (seed acknowledged_incidents): a known, explained gap should
-- not keep warning, or people learn to ignore warnings and miss the next real one.
-- A single missing day loses no data: every run asks for ads from the last two days,
-- so the next run collects the missed day's ads too. That case is a warning; data lost
-- for real is caught by assert_no_uncovered_days.

{{ config(severity = 'warn') }}

with days_collected as (
    select distinct collection_date from {{ ref('bronze_raw_files') }}
),

every_day as (
    select cast(day as date) as collection_date
    from generate_series(
        (select min(collection_date) from days_collected),
        (select max(collection_date) from days_collected),
        interval 1 day
    ) as s(day)
)

select e.collection_date as missing_day
from every_day e
left join days_collected d on d.collection_date = e.collection_date
where d.collection_date is null
  and e.collection_date not in (
      select incident_date from {{ ref('acknowledged_incidents') }} where kind = 'collection_gap'
  )
