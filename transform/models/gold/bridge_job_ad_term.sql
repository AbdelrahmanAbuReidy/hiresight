-- Gold bridge: one row per ad and the search term that found it. Resolves the many-to-many
-- between fact_job_ad and dim_search_term. Joining through it repeats an ad once per term,
-- so counts across it must use count(distinct ad_id) or count(distinct posting_id).

select
    ad_id,
    search_term,
    first_matched_on
from {{ ref('bridge_ad_term') }}
