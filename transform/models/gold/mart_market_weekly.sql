-- Gold mart: weekly hiring demand by system family, SINGAPORE ADS ONLY.
-- Grain: one row per week and system family.
--
-- Market statistics are Singapore-only (DATA_PREPARATION_PLAN section 13): the data comes
-- from Adzuna's Singapore board, so a handful of ads based abroad cannot describe any other
-- market. Buyer leads use every ad; this mart does not. A test enforces it.
--
-- Demand is counted three ways, from widest to narrowest:
--   ads                          every ad found by a keyword in the family
--   postings                     reposts counted once
--   postings_excl_known_sellers  without companies the registers mark as sellers
--                                (IT vendors, consultancies, recruitment agencies,
--                                government IT suppliers) or whose employer is hidden

with

ads as (
    select
        d.week_start,
        t.system_family,
        f.ad_id,
        f.posting_id,
        f.company_key,
        c.seller_hint is not null                             -- head offices excluded (Q66)
            or c.sells_it_to_government
            or c.is_employer_hidden                           as is_known_seller_or_hidden
    from {{ ref('fact_job_ad') }} f
    join {{ ref('bridge_job_ad_term') }} b on b.ad_id = f.ad_id
    join {{ ref('dim_search_term') }} t    on t.search_term = b.search_term
    join {{ ref('dim_date') }} d           on d.date_key = f.posted_date_key
    join {{ ref('dim_company') }} c        on c.company_key = f.company_key
    where f.is_singapore
)

select
    week_start,
    system_family,
    count(distinct ad_id)                                     as ads,
    count(distinct posting_id)                                as postings,
    count(distinct company_key)                               as hiring_companies,
    count(distinct posting_id) filter (where not is_known_seller_or_hidden)
                                                              as postings_excl_known_sellers
from ads
group by week_start, system_family
