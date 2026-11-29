-- Bronze, file level: one row per raw file (one search term on one collection day).
-- No cleaning here. It gives every field a declared type and records where the file came
-- from, so any later problem can be traced back to the exact file.

select
    replace(filename, '\', '/')                         as source_file,      -- same on Windows and Linux
    strptime(
        regexp_extract(replace(filename, '\', '/'), 'raw/(\d{4}/\d{2}/\d{2})/', 1),
        '%Y/%m/%d'
    )::date                                             as collection_date,  -- from the folder name
    query ->> '$'                                       as search_term,      -- ->> '$' turns JSON into plain text
    cast(fetched_at ->> '$' as timestamptz)             as fetched_at,
    cast(total_count ->> '$' as bigint)                 as api_total_count,  -- matches Adzuna reported
    cast(pages ->> '$' as integer)                      as pages_fetched,
    nullif(error ->> '$', '')                           as api_error,        -- empty text becomes null
    json_array_length(results)                          as ads_in_file,

    -- The declared shape of one ad. from_json converts the JSON text into typed columns
    -- once, and ignores any field not listed (such as Adzuna's internal __CLASS__ labels),
    -- so a new field from Adzuna cannot break the build.
    from_json(results, '[{
        "id": "VARCHAR", "title": "VARCHAR", "description": "VARCHAR", "created": "VARCHAR",
        "company":  {"display_name": "VARCHAR"},
        "location": {"display_name": "VARCHAR", "area": ["VARCHAR"]},
        "category": {"label": "VARCHAR"},
        "contract_type": "VARCHAR", "contract_time": "VARCHAR",
        "salary_min": "DOUBLE", "salary_max": "DOUBLE", "salary_is_predicted": "VARCHAR",
        "latitude": "DOUBLE", "longitude": "DOUBLE", "redirect_url": "VARCHAR"
    }]')                                                as results

from {{ source('adzuna', 'raw_files') }}
