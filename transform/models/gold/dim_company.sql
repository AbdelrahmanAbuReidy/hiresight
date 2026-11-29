-- Gold dimension: one row per real company, plus one "unknown member".
--
-- Key: company_key, our own id from entity resolution (step 5). Not the UEN: about a third
-- of companies have no reliable registration, and a key must exist for every row.
--
-- The unknown member, company_key 'unknown', named "Not in job ads", stands for any company
-- a fact refers to that never posted an ad: most GeBIZ suppliers and agencies. Facts point
-- to it instead of leaving the key empty, so an inner join can never silently drop them.

select
    company_id                                                as company_key,
    company_name,
    uen,
    registry_match_method,
    registry_match_confidence,
    registered_name,
    entity_type,
    company_type,
    registered_on,
    years_registered,
    industry,
    role_hint,                                                -- IT vendor, Consultancy, Recruitment agency
    seller_hint,                                              -- the same, without head offices (Q66)
    is_anonymous,
    is_job_platform,
    is_employer_hidden,                                       -- never a buyer lead
    is_government_buyer,
    gov_awards_bought,
    gov_it_awards_bought,
    gov_it_amount_bought_sgd,
    last_gov_it_award_bought,
    gov_awards_won,
    gov_it_awards_won,
    gov_it_amount_won_sgd,
    sells_it_to_government,
    ads,
    postings,
    false                                                     as is_unknown_member
from {{ ref('int_company_profile') }}

union all by name

select
    'unknown'                                                 as company_key,
    'Not in job ads'                                          as company_name,
    true                                                      as is_unknown_member
