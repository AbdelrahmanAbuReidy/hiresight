-- Data product: the "About this data" funnel in long form, one row per week and step, the
-- shape a funnel chart needs. Same numbers as product_signal_funnel, which stays wide.
-- Step names are short so the funnel chart shows them whole; "Not a known seller" means no
-- registry evidence of being a recruiter, IT vendor or consultancy.

select week_starting, step_order, step, postings
from (
    select week_starting, 1 as step_order, 'Mention a business system' as step, keyword_postings as postings
    from {{ ref('product_signal_funnel') }}
    union all
    select week_starting, 2, 'From a named employer', named_employer_postings
    from {{ ref('product_signal_funnel') }}
    union all
    select week_starting, 3, 'Not a known seller', without_seller_evidence
    from {{ ref('product_signal_funnel') }}
    union all
    select week_starting, 4, 'Likely buyer (AI)', likely_buyers
    from {{ ref('product_signal_funnel') }}
)
