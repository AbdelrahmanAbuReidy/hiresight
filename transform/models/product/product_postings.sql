-- Data product: one row per job posting found by a system keyword (reposts counted once).
-- This is what the public tool will show, so it is deliberately minimal:
--   kept:     title, company, date, system families, seniority, country, link to the ad
--   left out: the description (Adzuna's raw text may not be republished), salary, and
--             anything that could identify a person
-- Every row carries the link to the original ad and the credit Adzuna's terms require.
-- Only real, named employers: anonymous posters and job platforms are left out.
-- Buyer verdict (Modelling M6): the AI's verdict on the posting, or PENDING until the AI
-- reaches it; the text model's score ranks every posting either way.
-- Dashboard fields (DASHBOARD_PLAN.md): the week it first appeared, how long ago it was last
-- posted, how long and how often it has been advertised, and its place in the weekly lead
-- list. Whether an ad has closed cannot be known (CLEANING_QUESTIONS Q24), so recency stands
-- in for it.

with

verdicts as (
    -- the AI labels one ad per posting; if a posting ever has more, the latest answer counts
    select posting_id, ai_label, ai_reason
    from {{ ref('buyer_predictions') }}
    where ai_label is not null
    qualify row_number() over (partition by posting_id order by ai_labelled_at desc, ad_id desc) = 1
),

latest_ad as (
    -- a posting may have several ads (reposts); show the most recent one
    select *
    from {{ ref('fact_job_ad') }}
    where found_by_keyword
    qualify row_number() over (partition by posting_id order by posted_date_key desc, ad_id desc) = 1
),

reposts as (
    select posting_id, count(*) as ads_in_posting, min(posted_date_key) as first_posted_on
    from {{ ref('fact_job_ad') }}
    group by posting_id
),

postings as (

select
    a.posting_id,
    a.title,
    c.company_key,
    c.company_name,
    r.first_posted_on,
    a.posted_date_key                                         as last_posted_on,
    r.ads_in_posting,
    a.system_families,
    a.seniority_band,
    a.job_country,
    a.is_singapore,
    a.markets_in_title,
    coalesce(v.ai_label, 'PENDING')                           as ai_verdict,
    v.ai_reason,
    round(p.text_score, 3)                                    as text_model_score,
    a.redirect_url                                            as ad_url,
    'Powered by Adzuna'                                        as source_credit
from latest_ad a
join reposts r          on r.posting_id = a.posting_id
left join verdicts v    on v.posting_id = a.posting_id
left join {{ ref('buyer_predictions') }} p on p.ad_id = a.ad_id
join {{ ref('dim_company') }} c on c.company_key = a.company_key
where not c.is_employer_hidden

),

dated as (

select
    *,
    cast(date_trunc('week', first_posted_on) as date)         as first_posted_week,  -- its Monday
    {{ today_sgt() }} - last_posted_on                        as days_since_last_posted,
    last_posted_on - first_posted_on                          as days_advertised,
    -- "Hiring for" on the dashboard, for example "posted 3 times over 5 weeks"
    case
        when ads_in_posting = 1 then 'posted once'
        else 'posted ' || ads_in_posting || ' times' ||
            case
                when last_posted_on = first_posted_on then ' on the same day'
                when last_posted_on - first_posted_on = 1 then ' over 1 day'
                when last_posted_on - first_posted_on < 14 then ' over ' || (last_posted_on - first_posted_on) || ' days'
                else ' over ' || ((last_posted_on - first_posted_on) // 7) || ' weeks'
            end
    end                                                       as hiring_for,
    -- "Posted" on the dashboard
    case {{ today_sgt() }} - last_posted_on
        when 0 then 'today'
        when 1 then 'yesterday'
        else ({{ today_sgt() }} - last_posted_on) || ' days ago'
    end                                                       as posted_ago
from postings

),

company_best as (
    -- The weekly lead list, exactly as measured in Evaluation E2: the AI's buyers, one posting
    -- per company and week (its highest text model score; posting id breaks a tie)
    select posting_id, first_posted_week, text_model_score
    from dated
    where ai_verdict = 'BUYER'
    qualify row_number() over (partition by first_posted_week, company_key
                               order by text_model_score desc, try_cast(posting_id as bigint)) = 1
),

ranked as (
    select
        posting_id,
        row_number() over (partition by first_posted_week
                           order by text_model_score desc, try_cast(posting_id as bigint)) as lead_rank_in_week
    from company_best
)

select
    d.*,
    r.lead_rank_in_week,                                      -- empty unless the posting is a weekly lead
    -- The week slicer's label: the newest week is always "Latest week", so the dashboard can
    -- open on it and stay right as new weeks arrive; older weeks read "19 Oct 2026"
    case when d.first_posted_week = max(d.first_posted_week) over () then 'Latest week'
         else strftime(d.first_posted_week, '%-d %b %Y')
    end                                                       as week_label
from dated d
left join ranked r using (posting_id)
