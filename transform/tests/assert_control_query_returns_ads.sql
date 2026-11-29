-- all_newest is a control query with no keyword. Zero ads from it on any day means the
-- API or the collector broke, not that the market went quiet.
select collection_date
from {{ ref('bronze_raw_files') }}
where search_term = 'all_newest' and ads_in_file = 0
