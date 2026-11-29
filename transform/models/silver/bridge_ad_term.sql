-- Silver: one row per (ad, search term) pair. This is the bridge table of the star schema.
-- One ad can be found by several terms (the Flintex ad by dynamics_365, netsuite and sap),
-- and one term finds many ads. Storing the pairs here means stg_job_ads can keep exactly
-- one row per ad without losing which terms matched it.

select
    ad_id,
    search_term,
    min(collection_date)    as first_matched_on,     -- first day this term returned the ad
    count(*)                as times_returned        -- copies of this pair in bronze
from {{ ref('bronze_ads') }}
where search_term <> 'all_newest'                    -- the control query is not a keyword match
group by ad_id, search_term
