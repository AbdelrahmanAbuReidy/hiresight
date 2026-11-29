-- F1 (Evaluation E3, frozen 22 Oct 2026): how much of the keyword signal is noise, and who makes it?
--
-- Every Singapore posting a system keyword found, by what the registers say about whoever
-- posted it. Each posting falls in exactly one group, checked in this order, the same order
-- product_companies uses for its seller warning.

with postings as (
    -- one row per posting, with the company of its latest ad, as the data product does
    select posting_id, company_key
    from {{ ref('fact_job_ad') }}
    where found_by_keyword and is_singapore
    qualify row_number() over (partition by posting_id order by posted_date_key desc, ad_id desc) = 1
)

select
    case
        when c.is_employer_hidden                 then '1. Hidden employer (anonymous or job board)'
        when c.role_hint = 'Recruitment agency'   then '2. Recruitment agency'
        when c.role_hint = 'IT vendor'            then '3. IT vendor'
        when c.role_hint = 'Consultancy'          then '4. Consultancy'
        when c.sells_it_to_government             then '5. Government IT supplier'
        else                                           '6. No seller evidence'
    end                                                       as posted_by,
    count(*)                                                  as postings,
    round(100.0 * count(*) / sum(count(*)) over (), 1)        as pct_of_postings,
    count(distinct p.company_key)                             as companies
from postings p
join {{ ref('dim_company') }} c on c.company_key = p.company_key
group by 1
order by 1
