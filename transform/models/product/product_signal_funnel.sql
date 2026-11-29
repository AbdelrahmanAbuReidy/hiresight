-- Data product: the funnel on the dashboard's "About this data" page, by the week a posting
-- first appeared. Each step is part of the one before:
--   1. postings found by a system keyword
--   2. from named employers (no anonymous posters or job platforms): the data product
--   3. from companies the registers do not mark as sellers (recruiters, IT vendors,
--      consultancies, government IT suppliers)
--   4. of those, the ones the AI model calls buyers; plus how many it has not read yet

with

keyword_postings as (
    -- every posting with at least one keyword ad, dated by its first ad of any kind,
    -- the same way product_postings dates it
    select f.posting_id, min(f.posted_date_key) as first_posted_on
    from {{ ref('fact_job_ad') }} f
    where f.posting_id in (select posting_id from {{ ref('fact_job_ad') }} where found_by_keyword)
    group by f.posting_id
),

product as (
    select p.posting_id, p.ai_verdict, c.seller_evidence is null as no_seller_evidence
    from {{ ref('product_postings') }} p
    join {{ ref('product_companies') }} c on c.company_key = p.company_key
)

select
    cast(date_trunc('week', k.first_posted_on) as date)       as week_starting,
    count(*)                                                  as keyword_postings,
    count(p.posting_id)                                       as named_employer_postings,
    count(*) filter (where p.no_seller_evidence)              as without_seller_evidence,
    count(*) filter (where p.no_seller_evidence and p.ai_verdict = 'BUYER')
                                                              as likely_buyers,
    count(*) filter (where p.no_seller_evidence and p.ai_verdict = 'PENDING')
                                                              as not_yet_read_by_ai
from keyword_postings k
left join product p on p.posting_id = k.posting_id
group by 1
order by 1
