-- Fails if the market mart counts any ad that is not Singapore-based. Recomputes the total
-- from the fact table with the Singapore filter; the mart must match it exactly, so a
-- foreign ad leaking in (or the filter being removed) is caught.
with mart as (
    select system_family, sum(ads) as ads from {{ ref('mart_market_weekly') }} group by 1
),
expected as (
    select t.system_family, count(distinct f.ad_id) as ads
    from {{ ref('fact_job_ad') }} f
    join {{ ref('bridge_job_ad_term') }} b on b.ad_id = f.ad_id
    join {{ ref('dim_search_term') }} t    on t.search_term = b.search_term
    where f.is_singapore
    group by 1
)
select coalesce(m.system_family, e.system_family) as system_family, m.ads as mart_ads, e.ads as expected_ads
from mart m
full join expected e using (system_family)
where m.ads is distinct from e.ads
