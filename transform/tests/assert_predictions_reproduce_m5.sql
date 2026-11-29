-- Fails if the predictions used every day differ from the models scored once in M5
-- (docs/MODEL_COMPARISON.md), on Abdelrahman's sealed test set:
--   AI set-up A answered all 250 ads and flagged 26, of which 10 are buyers
--   the text model's 26 highest-scored ads hold 6 buyers
-- Guards against a changed prompt, model file or model input slipping into daily use.

with

test_set as (
    select l.ad_id, l.is_buyer, p.ai_label, p.text_score
    from {{ ref('fact_label') }} l
    join {{ ref('buyer_predictions') }} p on p.ad_id = l.ad_id
    where l.is_official and l.label_set = 'test'
),

ai as (
    select
        count(ai_label)                                              as answered,
        count(*) filter (where ai_label = 'BUYER')                   as flagged,
        count(*) filter (where ai_label = 'BUYER' and is_buyer)      as buyers
    from test_set
),

text_top as (
    select count(*) filter (where is_buyer) as buyers
    from (select * from test_set order by text_score desc limit 26)
)

select 'AI model: ' || answered || ' answered, ' || flagged || ' flagged, ' || buyers
       || ' buyers; M5 had 250, 26 and 10' as problem
from ai
where not (answered = 250 and flagged = 26 and buyers = 10)

union all

select 'text model: ' || buyers || ' buyers in its top 26; M5 had 6'
from text_top
where buyers <> 6
