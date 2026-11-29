-- Fails if a posting groups ads from different companies or different titles.
-- A repost is the same job from the same company, so a posting must never mix them.
select posting_id, count(distinct company_key) as companies, count(distinct title_key) as titles
from {{ ref('int_job_postings') }}
group by posting_id
having count(distinct company_key) > 1 or count(distinct title_key) > 1
