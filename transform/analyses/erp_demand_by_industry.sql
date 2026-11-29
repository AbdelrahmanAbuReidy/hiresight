-- Business question:
--   "In Singapore, which industries are hiring for ERP systems, counted in real postings
--    rather than ads, leaving out companies that sell IT or recruit, and anyone hiding
--    their name? Who are the companies?"
--
-- One query over the star schema: start at the fact, join out to the dimensions, filter and
-- group on the dimensions, count on the fact.

select
    coalesce(c.industry, '(industry unknown)')                as industry,
    count(distinct f.posting_id)                              as erp_postings,     -- reposts counted once
    count(distinct f.ad_id)                                   as erp_ads,
    count(distinct f.company_key)                             as companies,
    count(distinct f.posting_id) filter (where f.seniority_band in ('Manager', 'Leadership'))
                                                              as postings_manager_or_above,
    list(distinct c.company_name order by c.company_name)[1:5] as example_companies
from {{ ref('fact_job_ad') }}             f
join {{ ref('bridge_job_ad_term') }}      b on b.ad_id = f.ad_id             -- about what
join {{ ref('dim_search_term') }}         t on t.search_term = b.search_term
join {{ ref('dim_company') }}             c on c.company_key = f.company_key -- who
join {{ ref('dim_date') }}                d on d.date_key = f.posted_date_key -- when
where t.system_family = 'ERP'
  and f.is_singapore                                          -- market statistics: Singapore only
  and not c.is_employer_hidden                                -- a real, named employer
  and c.role_hint is null                                     -- not an IT vendor, consultancy or agency
  and not coalesce(c.sells_it_to_government, false)           -- not a government IT supplier
group by 1
order by erp_postings desc
