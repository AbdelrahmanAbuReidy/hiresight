-- Gold fact: one row per tender and supplier (18,464 rows, 12,052 tenders).
--
-- A tender split among several suppliers has one row each, so the number of tenders is
-- count(distinct tender_no), never count(*), which would overstate it by about half.
--
-- dim_company plays two roles here (a role-playing dimension): the buying agency and the
-- supplier. Either may be a company that never posted a job ad; it then points to the
-- unknown member ('unknown') rather than an empty key, so joins never drop awards.

select
    tender_no || '|' || coalesce(supplier_name, '(no supplier)') as award_key,
    tender_no,
    award_date                                                as award_date_key, -- -> dim_date
    coalesce(buyer_company_id, 'unknown')                     as buyer_company_key,    -- -> dim_company
    coalesce(supplier_company_id, 'unknown')                  as supplier_company_key, -- -> dim_company
    buying_agency,
    supplier_name,
    award_status,
    tender_description,
    is_it_purchase,
    awarded_amount_sgd
from {{ ref('int_tender_awards') }}
