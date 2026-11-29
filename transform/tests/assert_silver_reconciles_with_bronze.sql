-- Fails if silver lost or invented ads: every unique ad in bronze must appear exactly once
-- in silver, and nothing else. Returns the ads that are in one but not the other.

(select ad_id, 'in bronze, missing from silver' as problem from {{ ref('bronze_ads') }}
 except
 select ad_id, 'in bronze, missing from silver' from {{ ref('stg_job_ads') }})

union all

(select ad_id, 'in silver, not in bronze' from {{ ref('stg_job_ads') }}
 except
 select ad_id, 'in silver, not in bronze' from {{ ref('bronze_ads') }})
