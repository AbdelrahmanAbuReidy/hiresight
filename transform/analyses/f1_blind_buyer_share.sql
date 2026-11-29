-- F1, second part: of every keyword ad, how many come from a company actually buying a
-- system? Measured on Abdelrahman's blind labels only, weighted back to the population with
-- each ad's sampling weight (the samples drew rare search terms more often).

select
    label_set,
    count(*)                                                  as ads_labelled,
    count(*) filter (where is_buyer)                          as buyers,
    round(100.0 * sum(sampling_weight) filter (where is_buyer) / sum(sampling_weight), 2)
                                                              as weighted_buyer_pct
from {{ ref('fact_label') }}
where is_official
group by 1
order by 1 desc
