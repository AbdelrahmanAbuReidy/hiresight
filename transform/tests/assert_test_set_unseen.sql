-- Fails if any sealed test posting also appears in the training labels, by ad or by posting.
-- A model must never learn from an ad it will be graded on.
with test as (
    select f.ad_id, f.posting_id
    from {{ ref('stg_labels') }} l join {{ ref('fact_job_ad') }} f using (ad_id)
    where l.label_set = 'test'
),
training as (
    select f.ad_id, f.posting_id
    from {{ ref('stg_labels') }} l join {{ ref('fact_job_ad') }} f using (ad_id)
    where l.label_set <> 'test'
)
select t.ad_id, t.posting_id
from test t
where t.ad_id in (select ad_id from training)
   or t.posting_id in (select posting_id from training)
