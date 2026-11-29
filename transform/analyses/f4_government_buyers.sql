-- F4 (Evaluation E3, frozen 22 Oct 2026): which government agencies are hiring for systems,
-- and do they buy IT on GeBIZ?
--
-- Agencies are the companies that appear as buyers in the GeBIZ award records. For each one
-- with an AI-flagged buyer posting: its postings, and the IT contracts it has awarded.

select
    c.company_name                                            as agency,
    c.signal_postings                                         as keyword_postings,
    c.ai_buyer_postings,
    c.gov_it_awards_bought                                    as it_contracts_awarded,
    c.last_gov_it_award_bought                                as last_it_award,
    array_to_string(c.system_families, ', ')                  as systems_in_postings
from {{ ref('product_companies') }} c
where c.is_government_buyer
  and c.ai_buyer_postings > 0
order by c.ai_buyer_postings desc, c.signal_postings desc, c.company_name
