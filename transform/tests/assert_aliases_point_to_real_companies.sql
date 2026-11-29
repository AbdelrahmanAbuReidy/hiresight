-- Fails if the alias list maps a name to a company that does not exist in the data,
-- which would mean a typo in the seed creating a company out of nothing.
select a.alias_key, a.company_key
from {{ ref('company_aliases') }} a
where a.company_key not in (select standard_name from {{ ref('int_company_aliases') }})
