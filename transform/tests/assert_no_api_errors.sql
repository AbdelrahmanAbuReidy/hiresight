-- Fails if any saved file recorded an API error. A test passes when it returns no rows.
select source_file, api_error
from {{ ref('bronze_raw_files') }}
where api_error is not null
