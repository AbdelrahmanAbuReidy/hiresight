-- Fails if an ad carries a country that is neither Singapore nor in the foreign_places seed,
-- which would mean a typo or a broken join.
select ad_id, job_country
from {{ ref('stg_job_ads') }}
where job_country <> 'Singapore'
  and job_country not in (select country from {{ ref('foreign_places') }})
