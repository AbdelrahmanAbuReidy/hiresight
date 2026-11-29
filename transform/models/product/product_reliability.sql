-- Data product: how far the leads can be trusted, for the dashboard's reliability strip and
-- its "About this data" page. The figures are the published sealed-test result, read from a
-- seed and never recomputed here; a test checks the seed still matches the sealed test.

with

published as (
    select method, leads, confirmed_buyers, measured_on, source
    from {{ ref('published_reliability') }}
)

select
    method,
    leads,
    confirmed_buyers,
    round(confirmed_buyers / leads, 3)                        as confirmed_share,
    -- "about 7 times better than keyword search"
    round((confirmed_buyers / leads)
          / (select confirmed_buyers / leads from published where method = 'Keyword search'), 1)
                                                              as times_keyword_search,
    measured_on,
    source
from published
