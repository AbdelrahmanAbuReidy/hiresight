-- Gold fact: one row per unique job ad.
--
-- Counting rows counts ads. Real demand is count(distinct posting_id), because 9% of ads
-- repost an earlier ad (step 4). Search terms are in bridge_job_ad_term, not here, because
-- one ad can match several terms (many-to-many).
--
-- ad_id is a degenerate dimension: a key with no table of its own, used to reach the bridge
-- and the labels. Short per-ad descriptions (seniority, country, recency) are attributes on
-- the fact rather than tiny dimensions of their own, which would add joins and nothing else.

select
    -- keys
    ad_id,
    posting_id,
    company_id                                                as company_key,   -- -> dim_company
    posted_date                                               as posted_date_key, -- -> dim_date

    -- what the ad is
    title,
    description,
    category,
    contract_type,
    contract_time,
    seniority_band,
    system_families,                                          -- convenience copy; the bridge is the source of truth
    terms_matched,
    found_by_keyword,
    names_a_product,
    markets_in_title,

    -- where and when
    job_country,
    is_singapore,                                             -- market statistics use only these
    location_name,
    created_sgt,
    first_collected_on,
    days_since_posted,
    is_recent_30d,

    -- data quality flags
    is_repost,
    is_truncated,

    -- pay, where Adzuna has it
    salary_min,
    salary_max,

    -- link to the original ad, required by Adzuna's terms wherever an ad is shown
    redirect_url
from {{ ref('int_job_ads_enriched') }}
