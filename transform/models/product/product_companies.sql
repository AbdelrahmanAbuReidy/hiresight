-- Data product: one row per real, named company with at least one keyword-matched posting.
-- What a salesperson needs to judge a lead: what the company is, what it is hiring for,
-- and the evidence from official sources that it buys or sells systems.
-- seller_evidence marks companies the registers identify as sellers (IT vendors,
-- consultancies, recruitment agencies, government IT suppliers): likely not buyers.

with

postings as (
    select
        company_key,
        count(*)                                              as signal_postings,
        count(*) filter (where last_posted_on >= {{ today_sgt() }} - 30)
                                                              as signal_postings_last_30_days,
        count(*) filter (where seniority_band in ('Manager', 'Leadership'))
                                                              as postings_manager_or_above,
        count(*) filter (where ai_verdict = 'BUYER')          as ai_buyer_postings,
        count(*) filter (where ai_verdict = 'BUYER' and last_posted_on >= {{ today_sgt() }} - 30)
                                                              as ai_buyer_postings_last_30_days,
        max(last_posted_on)                                   as latest_posting_on,
        list_sort(list_distinct(flatten(list(system_families)))) as system_families
    from {{ ref('product_postings') }}
    group by company_key
)

select
    c.company_key,
    c.company_name,
    c.industry,
    c.company_type,
    c.years_registered,
    c.registry_match_confidence in ('high', 'medium')         as is_registry_matched,
    p.signal_postings,
    p.signal_postings_last_30_days,
    p.postings_manager_or_above,
    p.ai_buyer_postings,
    p.ai_buyer_postings_last_30_days,
    p.latest_posting_on,
    p.system_families,
    c.is_government_buyer,
    c.gov_it_awards_bought,
    c.last_gov_it_award_bought,
    c.sells_it_to_government,
    c.gov_it_awards_won,
    case
        when c.seller_hint is not null then c.seller_hint     -- head offices excluded (Q66)
        when c.sells_it_to_government then 'Government IT supplier'
    end                                                       as seller_evidence,
    'Powered by Adzuna; ACRA and GeBIZ from data.gov.sg (Singapore Open Data Licence)'
                                                              as source_credit
from postings p
join {{ ref('dim_company') }} c on c.company_key = p.company_key
