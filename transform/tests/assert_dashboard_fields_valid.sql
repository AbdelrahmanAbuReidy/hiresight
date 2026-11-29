-- Fails if a field the dashboard relies on is wrong. Each check returns the problem it found.
--   1. a posting's week is the Monday of the week it first appeared
--   2. recency is never missing or negative
--   3. "Hiring for" agrees with the number of ads in the posting
--   4. each funnel step is part of the one before
--   5. the funnel adds up to the data product
--   6. the system-family bridge has no duplicate pair, and covers every posting that names a family
--   7. the weekly lead list has one posting per company and week, ranks 1, 2, 3... without gaps, AI buyers only

select 'week does not hold the first posting: ' || posting_id as problem
from {{ ref('product_postings') }}
where isodow(first_posted_week) <> 1
   or first_posted_on < first_posted_week
   or first_posted_on >= first_posted_week + 7

union all

select 'recency missing or negative: ' || posting_id
from {{ ref('product_postings') }}
where days_since_last_posted is null or days_since_last_posted < 0
   or days_advertised is null or days_advertised < 0

union all

select 'hiring_for disagrees with ads_in_posting: ' || posting_id
from {{ ref('product_postings') }}
where (ads_in_posting = 1) <> (hiring_for = 'posted once')

union all

select 'funnel steps out of order in the week of ' || week_starting
from {{ ref('product_signal_funnel') }}
where not (keyword_postings >= named_employer_postings
       and named_employer_postings >= without_seller_evidence
       and without_seller_evidence >= likely_buyers + not_yet_read_by_ai)

union all

select 'funnel does not add up to the data product'
where (select sum(named_employer_postings) from {{ ref('product_signal_funnel') }})
   <> (select count(*) from {{ ref('product_postings') }})

union all

select 'duplicate posting and family in the bridge: ' || posting_id
from {{ ref('product_posting_systems') }}
group by posting_id, system_family
having count(*) > 1

union all

select 'posting missing from the bridge: ' || posting_id
from {{ ref('product_postings') }}
where len(system_families) > 0
  and posting_id not in (select posting_id from {{ ref('product_posting_systems') }})

union all

select 'lead list broken in the week of ' || first_posted_week
from {{ ref('product_postings') }}
where lead_rank_in_week is not null
group by first_posted_week
having count(*) <> count(distinct company_key)
    or max(lead_rank_in_week) <> count(*)
    or count(*) filter (where ai_verdict <> 'BUYER') > 0
