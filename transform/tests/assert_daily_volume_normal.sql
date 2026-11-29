-- Warns when a day looks like a failed or partial collection, in either of two ways:
--   1. fewer search terms ran than the day before (a term failed or was skipped), or
--   2. far fewer ads than usual: under a third of the median of the previous 14 days that
--      ran the same number of terms.
-- Comparing with recent days of the same search list matters: on 4 Oct 2026 the list grew
-- from 12 to 39 (11 terms plus the control query, then 38 plus the control), and against the
-- median of all days, 30 Sep (367 ads from 12) warned on every run although nothing failed
-- (CLEANING_QUESTIONS Q68).

{{ config(severity = 'warn') }}

with per_day as (
    select collection_date,
           count(distinct search_term) as terms_run,
           sum(ads_in_file) as ad_copies
    from {{ ref('bronze_raw_files') }}
    group by collection_date
),

compared as (
    select a.collection_date,
           a.terms_run,
           a.ad_copies,
           lag(a.terms_run) over (order by a.collection_date) as terms_day_before,
           (select median(b.ad_copies) from per_day b
             where b.terms_run = a.terms_run
               and b.collection_date between a.collection_date - 14 and a.collection_date - 1
           ) as recent_median,
           (select count(*) from per_day b
             where b.terms_run = a.terms_run
               and b.collection_date between a.collection_date - 14 and a.collection_date - 1
           ) as recent_days
    from per_day a
)

select *
from compared
where terms_run < terms_day_before
   or (recent_days >= 7 and ad_copies < recent_median / 3)
