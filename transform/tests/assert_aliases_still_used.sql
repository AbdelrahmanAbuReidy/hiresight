-- Warns if an alias no longer matches any name in the data: the seed has gone stale, or the
-- standardising rules changed and now produce a different name for that company.
{{ config(severity = 'warn') }}
select a.alias_key
from {{ ref('company_aliases') }} a
where a.alias_key not in (select standard_name from {{ ref('int_company_aliases') }})
