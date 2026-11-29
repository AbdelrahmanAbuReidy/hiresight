-- Gold dimension: one row per search term the collector uses (38), with its system family.
-- A named product (SAP, Salesforce) signals a specific purchase more strongly than a
-- category word (ERP, CRM).

select
    search_term,
    system_family,
    is_named_product
from {{ ref('search_terms') }}
