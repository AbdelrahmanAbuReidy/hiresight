-- Data product: weekly hiring demand by system family, Singapore ads only (see
-- mart_market_weekly). Counts only: no ad text, no company names.

select
    *,
    'Powered by Adzuna'                                        as source_credit
from {{ ref('mart_market_weekly') }}
