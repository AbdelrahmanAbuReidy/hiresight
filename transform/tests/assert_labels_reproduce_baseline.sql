-- Fails if the warehouse no longer reproduces the September draft figure: 12.6% of keyword
-- ads labelled buyers, weighted (BUILD_LOG step 4). History only: the official baseline comes
-- from the October blind labels (assert_official_label_shares).
-- If the labels are deliberately changed, this number must be re-stated on purpose, in the
-- build log and here, never allowed to drift unnoticed.
with baseline as (
    select sum(sampling_weight) filter (where is_buyer) / sum(sampling_weight) as weighted_buyer_share
    from {{ ref('stg_labels') }}
    where label_round = 'draft_sept' and label_set = 'review'
)
select weighted_buyer_share
from baseline
where abs(weighted_buyer_share - 0.126) >= 0.0005
