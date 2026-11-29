-- Bronze: the ACRA register, one row per entity (UEN), typed. Nothing removed: deregistered
-- entities are kept, because an ad can use a name that has since been struck off or renamed.
-- ACRA writes "na" for empty values; those become null.

select
    uen,
    entity_name,
    entity_type_description                                   as entity_type,       -- Local Company, Sole Proprietorship, ...
    nullif(company_type_description, 'na')                    as company_type,      -- Exempt Private, Public, ...
    entity_status_description                                 as entity_status,
    entity_status_description in ('Live', 'Live Company')     as is_live,
    try_cast(nullif(registration_incorporation_date, 'na') as date)
                                                              as registered_on,
    nullif(primary_ssic_code, 'na')                           as primary_ssic_code, -- industry code
    nullif(primary_ssic_description, 'na')                    as primary_ssic_description,
    nullif(secondary_ssic_code, 'na')                         as secondary_ssic_code,
    try_cast(nullif(no_of_officers, 'na') as integer)         as officers,
    -- 15 former-name columns become one list, empty ones dropped
    list_filter(
        [former_entity_name1, former_entity_name2, former_entity_name3, former_entity_name4,
         former_entity_name5, former_entity_name6, former_entity_name7, former_entity_name8,
         former_entity_name9, former_entity_name10, former_entity_name11, former_entity_name12,
         former_entity_name13, former_entity_name14, former_entity_name15],
        lambda name: name is not null and name <> 'na'
    )                                                         as former_names,
    nullif(postal_code, 'na')                                 as postal_code
from {{ source('external', 'acra_detail') }}
