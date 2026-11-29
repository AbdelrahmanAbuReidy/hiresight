-- F3 (Evaluation E3, frozen 22 Oct 2026): how many new likely buyers does a founder get each week?
--
-- Companies with at least one AI-flagged buyer posting first posted that week, and how many
-- of them had not been flagged in any earlier week. Leads are valid in any country, so no
-- Singapore filter. The first weeks are "new" by construction (there is no earlier week),
-- and the current week is still filling up.

with flagged as (
    select distinct company_key, first_posted_week as week_starting
    from {{ ref('product_postings') }}
    where ai_verdict = 'BUYER'
),

first_flag as (
    select company_key, min(week_starting) as first_week
    from flagged
    group by 1
)

select
    f.week_starting,
    count(*)                                                  as buyer_companies,
    count(*) filter (where f.week_starting = ff.first_week)   as new_buyer_companies,
    count(*) filter (where f.week_starting > ff.first_week)   as flagged_again,
    {{ today_sgt() }} < f.week_starting + 7                   as week_incomplete
from flagged f
join first_flag ff using (company_key)
group by f.week_starting
order by f.week_starting
