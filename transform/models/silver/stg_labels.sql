-- Silver: every hand label in long format. Grain: one row per ad, labeller, set and round.
--
-- Two labelling rounds, kept apart by label_round:
--   final_oct   THE OFFICIAL LABELS. Abdelrahman's, all given blind, in the binary form the
--               classifier is judged on (BUYER, NOT_BUYER, UNSURE):
--                 training  the original 300 sampled ads, relabelled in October
--                 test      the 250-posting sealed test set, used once for the final comparison
--   draft_sept  the September Data Understanding round, kept as history: an AI-assisted first
--               draft of 250 review labels, the 50-ad blind holdout labelled independently by
--               Abdelrahman and by Claude, and their adjudicated gold. Its figures (12.6%,
--               kappa 0.71) stay reproducible, but the round was replaced after the blind
--               relabel showed the draft overstated buyers (MODELLING_QUESTIONS Q72 to Q74)
--
-- label_kind keeps kinds of evidence apart: independent (labelled blind), reviewed (a draft
-- checked by a second person), adjudicated (decided after reading two labels; never counted
-- as a labeller). Every label carries its sampling weight, because rare search terms were
-- over-sampled; estimates must weight each ad by how many real ads it stands for.

with

sept_key as (
    select row_id, ad_id, search_term as stratum,
           cast(stratum_weight as double) as sampling_weight, "set" as label_set
    from {{ source('labelling', 'sample_key') }}
),

sept as (
    select row_id, 'claude' as labeller, 'reviewed' as label_kind, final_label as label
    from {{ source('labelling', 'review_labels') }}
    union all
    select row_id, 'abdelrahman', 'independent', human_label from {{ source('labelling', 'holdout_labels') }}
    union all
    select row_id, 'claude', 'independent', claude_label from {{ source('labelling', 'holdout_labels') }}
    union all
    select row_id, 'gold', 'adjudicated', gold_label from {{ source('labelling', 'holdout_labels') }}
),

test_key as (
    select "row" as row_id, ad_id, stratum, cast(sampling_weight as double) as sampling_weight
    from {{ source('labelling', 'test_key') }}
)

-- the September draft round
select
    k.ad_id, 'draft_sept' as label_round, k.label_set, l.labeller, l.label_kind, l.label,
    l.label = 'BUYER' as is_buyer, k.stratum, k.sampling_weight,
    cast(k.row_id as integer) as sample_row_id
from sept l
join sept_key k on k.row_id = l.row_id

union all

-- official: the October blind relabel of the same 300 ads, used to build models
select
    k.ad_id, 'final_oct', 'training', 'abdelrahman', 'independent', r.label,
    r.label = 'BUYER', k.stratum, k.sampling_weight, cast(k.row_id as integer)
from {{ source('labelling', 'relabel_labels') }} r
join sept_key k on k.row_id = r."row"

union all

-- official: the sealed test set, used once for the final comparison
select
    k.ad_id, 'final_oct', 'test', 'abdelrahman', 'independent', t.label,
    t.label = 'BUYER', k.stratum, k.sampling_weight, cast(k.row_id as integer)
from {{ source('labelling', 'test_labels') }} t
join test_key k on k.row_id = t."row"
