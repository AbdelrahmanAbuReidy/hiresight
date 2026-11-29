-- Bronze: GeBIZ government procurement awards, typed, nothing removed.
-- Grain: one row per tender and supplier. A tender split among many suppliers (a panel
-- contract) has many rows: one finance-ministry tender has 135.

select
    tender_no,
    tender_description,
    agency                                                    as buying_agency,
    strptime(award_date, '%d/%m/%Y')::date                    as award_date,   -- Singapore dates are day first: 6/9/2021 is 6 September
    tender_detail_status                                      as award_status,
    -- "Awarded to No Suppliers" rows carry the placeholder "Unknown", which must never
    -- become a company called Unknown
    case when tender_detail_status = 'Awarded to No Suppliers' then null
         else supplier_name
    end                                                       as supplier_name,
    cast(awarded_amt as decimal(18, 2))                       as awarded_amount_sgd
from {{ source('external', 'gebiz_awards') }}
