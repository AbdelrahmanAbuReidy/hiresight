-- Silver: a name index of the ACRA register, for matching companies to their registration.
-- One row per entity and name: its current name plus every former name, each cleaned with
-- the same standardise_company_name macro as the company names in the ads, so the two sides
-- are compared like for like. Built once as a table, because cleaning 2 million names is the
-- slow part of matching.

with

names as (
    select uen, entity_name as registered_name, 'current' as name_kind
    from {{ ref('bronze_acra_entities') }}

    union all

    select uen, unnest(former_names) as registered_name, 'former' as name_kind
    from {{ ref('bronze_acra_entities') }}
)

select
    n.uen,
    n.registered_name,
    n.name_kind,
    {{ standardise_company_name('n.registered_name') }}       as standard_name,
    -- same rule as company_id in int_company_aliases: spaces ignored ("rolls royce" = "rollsroyce")
    replace({{ standardise_company_name('n.registered_name') }}, ' ', '')
                                                              as match_key,
    e.is_live,
    e.entity_type,
    e.officers,
    e.registered_on
from names n
join {{ ref('bronze_acra_entities') }} e on e.uen = n.uen
