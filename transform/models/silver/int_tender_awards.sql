-- Silver: GeBIZ government awards, each linked to the companies in our ads where possible.
-- One row per tender and supplier, as in bronze.
--
-- Both sides of the purchase are linked:
--   buying agency  -> a company in the ads, so a government employer gains its buying history
--   supplier       -> a company in the ads, so a firm that sells systems to government is known
-- Names are matched with the same standardise_company_name macro as everywhere else.
-- Agency names first lose a bracketed short form and a dash suffix:
--   "Government Technology Agency  (GovTech)"           -> "Government Technology Agency"
--   "Ministry of Home Affairs - Ministry Headquarter 1" -> "Ministry of Home Affairs"

with

awards as (
    select
        *,
        trim(regexp_replace(regexp_replace(buying_agency, '\s*\(.*?\)\s*', ' ', 'g'), '\s+-\s+.*$', ''))
                                                              as agency_name_clean,
        -- IT purchase, by a precision-first keyword list: a loose list ("system", "platform",
        -- "data") wrongly caught audio-visual systems, wafer equipment and renovations. This
        -- list misses some real IT buys, so IT counts are a lower bound (BUILD_LOG step 14).
        regexp_matches(lower(tender_description),
            '\b(software|erp|crm|ict|information technology|it systems?|it services|it infrastructure'
            || '|cloud|cyber|cybersecurity|application development|application maintenance|digital platform'
            || '|data analytics|data platform|saas|licences?|licenses?|website|web portal|portal|database'
            || '|sap|oracle|microsoft|salesforce|servicenow|mobile app|system integration|system development'
            || '|information system|management system)\b')    as is_it_purchase
    from {{ ref('bronze_gebiz_awards') }}
),

companies as (
    select company_id from {{ ref('int_companies') }} where not is_employer_hidden
)

select
    a.tender_no,
    a.tender_description,
    a.award_date,
    a.award_status,
    a.awarded_amount_sgd,
    a.is_it_purchase,
    a.buying_agency,
    buyer.company_id                                          as buyer_company_id,
    a.supplier_name,
    seller.company_id                                         as supplier_company_id
from awards a
left join companies buyer
       on buyer.company_id = replace({{ standardise_company_name('a.agency_name_clean') }}, ' ', '')
left join companies seller
       on seller.company_id = replace({{ standardise_company_name('a.supplier_name') }}, ' ', '')
