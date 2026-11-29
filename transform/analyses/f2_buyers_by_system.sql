-- F2, second part: which kinds of system have the most likely buyers?
--
-- A posting can name several system families (an ERP role that also mentions procurement),
-- so it is counted once in each; the rows therefore add up to more than the postings.

with families as (
    select p.posting_id, p.ai_verdict, p.company_key, unnest(p.system_families) as system_family
    from {{ ref('product_postings') }} p
    where p.is_singapore
)

select
    system_family,
    count(*)                                                  as postings,
    count(*) filter (where ai_verdict = 'BUYER')              as ai_buyers,
    round(100.0 * count(*) filter (where ai_verdict = 'BUYER') / count(*), 1)
                                                              as pct_flagged,
    count(distinct company_key) filter (where ai_verdict = 'BUYER')
                                                              as buyer_companies
from families
group by 1
order by ai_buyers desc
