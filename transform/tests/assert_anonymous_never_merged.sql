-- Fails if an anonymous spelling ("Confidential") and a real company end up in one company.
-- An anonymous poster must never inherit a real company's ads, or lend it theirs.
select company_id
from {{ ref('int_company_aliases') }}
group by company_id
having bool_or(is_anonymous) <> bool_and(is_anonymous)
