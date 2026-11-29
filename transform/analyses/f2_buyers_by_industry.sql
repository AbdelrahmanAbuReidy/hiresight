-- F2 (Evaluation E3, frozen 22 Oct 2026): which industries have the most likely buyers?
--
-- Singapore postings in the data product, by the company's ACRA industry section.
-- "AI buyers" are AI-flagged, not confirmed: about 4 in 10 were real on the sealed test,
-- so compare industries with each other, on the same yardstick, not as absolute counts.

select
    coalesce(c.industry, '(not matched to the register)')     as industry,
    count(*)                                                  as postings,
    count(*) filter (where p.ai_verdict = 'BUYER')            as ai_buyers,
    round(100.0 * count(*) filter (where p.ai_verdict = 'BUYER') / count(*), 1)
                                                              as pct_flagged,
    count(distinct p.company_key) filter (where p.ai_verdict = 'BUYER')
                                                              as buyer_companies
from {{ ref('product_postings') }} p
join {{ ref('product_companies') }} c on c.company_key = p.company_key
where p.is_singapore
group by 1
order by ai_buyers desc
