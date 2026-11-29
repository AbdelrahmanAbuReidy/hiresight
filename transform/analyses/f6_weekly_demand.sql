-- F6 (Evaluation E3, frozen 22 Oct 2026): how is demand moving week to week? Singapore only.
--
-- Weekly keyword postings by system family, from mart_market_weekly, beside three checks on
-- the collection itself, so a change in the market can be told from a change in what was
-- collected:
--   fewest_terms      the fewest search terms run on any day of the week (11 until 3 Oct, then 38)
--   board_index       Adzuna's own daily count of all new ads on the board (the control query
--                     all_newest), averaged over the week: the board's overall volume
--   not_collected     ads Adzuna reported for our terms that the collector's six-page cap left out
--   vs_board          keyword postings for every point of board volume, as an index where the
--                     first week with all 38 terms (5 Oct) is 100: if demand only followed the
--                     board's volume, this would stay near 100

with demand as (
    pivot (
        select week_start, system_family, postings
        from {{ ref('mart_market_weekly') }}
    )
    on system_family using sum(postings)
    group by week_start
),

total as (
    -- every Singapore keyword posting once, however many families it names
    select d.week_start, count(distinct f.posting_id) as keyword_postings
    from {{ ref('fact_job_ad') }} f
    join {{ ref('dim_date') }} d on d.date_key = f.posted_date_key
    where f.found_by_keyword and f.is_singapore
    group by 1
),

runs_by_day as (
    select
        run_date,
        count(distinct query) filter (where query <> 'all_newest')         as search_terms,
        max(total_matching) filter (where query = 'all_newest')           as board_count,
        sum(total_matching - ads_saved) filter (where query <> 'all_newest') as not_collected
    from {{ source('collector', 'runs') }}
    group by 1
),

collection as (
    select
        cast(date_trunc('week', run_date) as date)            as week_start,
        min(search_terms)                                     as fewest_terms,
        round(avg(board_count))                               as board_index,
        sum(not_collected)                                    as not_collected
    from runs_by_day
    group by 1
)

select
    d.week_start,
    c.fewest_terms,
    c.board_index,
    c.not_collected,
    t.keyword_postings,
    round(100.0 * (t.keyword_postings / c.board_index)
          / max(case when d.week_start = date '2026-10-05' then t.keyword_postings / c.board_index end) over ())
                                                              as vs_board,
    d.* exclude (week_start)
from demand d
join total t using (week_start)
left join collection c using (week_start)
order by d.week_start
