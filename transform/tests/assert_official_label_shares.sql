-- Fails if the official labels (round final_oct, Abdelrahman's, given blind) no longer give the
-- recorded buyer shares, weighted by sampling weight (MODELLING_QUESTIONS Q72 and Q74):
--   training, the 300 relabelled ads   6.45%
--   test, the 250-posting sealed set   4.42%
-- These are the honest keyword baseline: about one ad in 15 to 20 comes from a real buyer.
-- A label changed on purpose must be re-stated here and in the build log, never drift.
with shares as (
    select label_set,
           sum(sampling_weight) filter (where is_buyer) / sum(sampling_weight) as weighted_buyer_share
    from {{ ref('stg_labels') }}
    where label_round = 'final_oct'
    group by label_set
)
select label_set, weighted_buyer_share
from shares
where (label_set = 'training' and abs(weighted_buyer_share - 0.0645) >= 0.0005)
   or (label_set = 'test'     and abs(weighted_buyer_share - 0.0442) >= 0.0005)
   or label_set not in ('training', 'test')
