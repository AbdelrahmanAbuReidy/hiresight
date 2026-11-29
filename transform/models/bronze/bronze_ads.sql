-- Bronze, ad level: one row per ad per file, so one ad appears once for every day and
-- search term that returned it. Duplicates are kept on purpose; silver removes them.
-- Values stay exactly as Adzuna sent them (text dates, nested fields flattened only).

select
    f.source_file,
    f.collection_date,
    f.search_term,
    f.fetched_at,
    ad.id                       as ad_id,
    ad.title,
    ad.company.display_name     as company_name,
    ad.description,
    ad.created                  as created_raw,          -- text, converted to a timestamp in silver
    ad.location.display_name    as location_name,
    ad.location.area            as location_area,        -- a list, e.g. [Singapore, Central, Kallang]
    ad.category.label           as category,
    ad.contract_type,
    ad.contract_time,
    ad.salary_min,
    ad.salary_max,
    ad.salary_is_predicted,
    ad.latitude,
    ad.longitude,
    ad.redirect_url
from {{ ref('bronze_raw_files') }} as f,
     unnest(f.results) as t(ad)                          -- one output row per element of the list
