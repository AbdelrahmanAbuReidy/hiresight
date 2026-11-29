-- Fails if any email address or Singapore phone number survives cleaning.
-- The tool is public, so recruiters' contact details must never reach it.
select ad_id, title
from {{ ref('stg_job_ads') }}
where regexp_matches(description, '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
   or regexp_matches(description, '(\+65[ -]?)?\b[689]\d{3}[ -]?\d{4}\b')
   or regexp_matches(title, '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
