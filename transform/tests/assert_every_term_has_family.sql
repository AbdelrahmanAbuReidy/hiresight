-- Fails if the collector uses a search term missing from the search_terms seed, which
-- would leave its ads without a system family. Catches a new term added to the collector.
select distinct b.search_term
from {{ ref('bridge_ad_term') }} b
left join {{ ref('search_terms') }} t on t.search_term = b.search_term
where t.search_term is null
