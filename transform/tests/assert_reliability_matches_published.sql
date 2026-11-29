-- Fails if the reliability figures shown to users (seed published_reliability) differ from
-- the sealed-test result: Abdelrahman's 250 blind test labels against the AI model's answers.
--   AI model:       of the ads it flagged, how many are buyers
--   Keyword search: every test ad is a keyword ad, so of all 250, how many are buyers

with

test_set as (
    select l.is_buyer, p.ai_label
    from {{ ref('fact_label') }} l
    join {{ ref('buyer_predictions') }} p on p.ad_id = l.ad_id
    where l.is_official and l.label_set = 'test'
),

measured as (
    select 'AI model' as method,
           count(*) filter (where ai_label = 'BUYER')                 as leads,
           count(*) filter (where ai_label = 'BUYER' and is_buyer)    as confirmed_buyers
    from test_set
    union all
    select 'Keyword search', count(*), count(*) filter (where is_buyer)
    from test_set
)

select 'published figure for ' || method || ' does not match the sealed test' as problem
from measured m
full join {{ ref('published_reliability') }} s using (method)
where s.leads is distinct from m.leads
   or s.confirmed_buyers is distinct from m.confirmed_buyers
