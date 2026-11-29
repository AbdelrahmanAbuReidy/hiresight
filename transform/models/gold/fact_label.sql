-- Gold fact: one row per ad, labeller, set and round.
-- Use is_official (round final_oct: Abdelrahman's blind training relabel and sealed test set);
-- draft_sept is the September history. Estimates must be weighted by sampling_weight.

select
    ad_id,                                                    -- -> fact_job_ad
    stratum                                                   as search_term,   -- -> dim_search_term
    label_round,
    label_round = 'final_oct'                                 as is_official,
    label_set,
    labeller,
    label_kind,
    label,
    is_buyer,
    sampling_weight
from {{ ref('stg_labels') }}
