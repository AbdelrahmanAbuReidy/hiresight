-- Fails if a missing day was NOT rescued by the next day's run, that is, two or more
-- days in a row have no files. Ads posted on such a day may never have been collected.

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
),

flagged as (
    select
        e.collection_date,
        d.collection_date is null                                       as is_missing,
        lead(d.collection_date is null) over (order by e.collection_date) as next_day_missing
    from every_day e
    left join days_collected d on d.collection_date = e.collection_date
)

select collection_date as uncovered_day
from flagged
where is_missing and next_day_missing
