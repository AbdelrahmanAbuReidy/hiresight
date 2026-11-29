-- Silver: agreement between labels, in SQL.
--   five labels / buyer or not   September: Abdelrahman and Claude, independently, on the 50-ad
--                                holdout (reproduces analysis/holdout_agreement.py)
--   retest, buyer or not         Abdelrahman in September against Abdelrahman in October on the
--                                same 50 ads: how stable one person's judgement is over time
--
-- Cohen's kappa corrects raw agreement for luck:
--   observed  = share of ads both labellers labelled the same
--   expected  = share they would agree on by chance, given how often each uses each label
--               = sum over labels of (share of A's labels) x (share of B's labels)
--   kappa     = (observed - expected) / (1 - expected)
-- 1 is perfect agreement, 0 is no better than chance.
-- Computed twice: on all five labels, and on the question that matters, buyer or not.

with

pairs as (
    select
        ad_id,
        max(label) filter (where labeller = 'abdelrahman')          as label_a,
        max(label) filter (where labeller = 'claude')               as label_b
    from {{ ref('stg_labels') }}
    where label_round = 'draft_sept' and label_kind = 'independent'   -- never the gold labels
    group by ad_id
),

retest as (
    select
        ad_id,
        max(label) filter (where label_round = 'draft_sept')        as label_a,
        max(label) filter (where label_round = 'final_oct')         as label_b
    from {{ ref('stg_labels') }}
    where labeller = 'abdelrahman' and label_set in ('holdout', 'training')
    group by ad_id
    having count(*) filter (where label_round = 'draft_sept') = 1   -- the 50 holdout ads only
),

both_views as (
    select ad_id, 'five labels' as comparison, label_a as a, label_b as b from pairs
    union all
    select ad_id, 'buyer or not',
           case when label_a = 'BUYER' then 'BUYER' else 'NOT_BUYER' end,
           case when label_b = 'BUYER' then 'BUYER' else 'NOT_BUYER' end
    from pairs
    union all
    select ad_id, 'retest, buyer or not',
           case when label_a = 'BUYER' then 'BUYER' else 'NOT_BUYER' end,
           case when label_b = 'BUYER' then 'BUYER' else 'NOT_BUYER' end
    from retest
),

observed as (
    select comparison, count(*) as ads, avg(case when a = b then 1.0 else 0.0 end) as observed_agreement
    from both_views
    group by comparison
),

-- how often each labeller used each label
usage as (
    select comparison, a as label, count(*) as n_a, 0 as n_b from both_views group by 1, 2
    union all
    select comparison, b, 0, count(*) from both_views group by 1, 2
),

chance as (
    select u.comparison, sum((u.n_a / o.ads) * (u.n_b / o.ads)) as expected_agreement
    from (select comparison, label, sum(n_a) as n_a, sum(n_b) as n_b from usage group by 1, 2) u
    join observed o using (comparison)
    group by u.comparison
)

select
    o.comparison,
    o.ads,
    round(o.observed_agreement, 3)                                   as observed_agreement,
    round(c.expected_agreement, 3)                                   as expected_agreement,
    round((o.observed_agreement - c.expected_agreement) / nullif(1 - c.expected_agreement, 0), 2)
                                                                     as cohens_kappa
from observed o
join chance c using (comparison)
