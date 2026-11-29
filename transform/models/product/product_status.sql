-- Data product: one row saying how fresh the data is, for the "last refreshed" line on every
-- dashboard page (DASHBOARD_PLAN, rule 6), with the credits that must appear beside the data.

select
    max(last_posted_on)                                       as data_through,
    strftime(current_timestamp at time zone 'Asia/Singapore', '%d %b %Y, %H:%M')
                                                              as built_at_sgt,
    count(*)                                                  as postings,
    count(*) filter (where ai_verdict = 'PENDING')            as postings_waiting_for_ai,
    'Powered by Adzuna. ACRA and GeBIZ: data.gov.sg, Singapore Open Data Licence.'
                                                              as credits
from {{ ref('product_postings') }}
