-- Rungs 2 and 3 in daily use: for every keyword-matched ad, the text model's score and,
-- where the AI has reached it, the AI's verdict and its one-line reason.
-- Written by pipeline/predict.py with the models frozen in Modelling and tested once in M5.

with

text_scores as (
    select ad_id, cast(text_score as double) as text_score
    from {{ source('predictions', 'text_scores') }}
),

ai_labels as (
    select
        cast(ad_id as varchar)                                as ad_id,
        label                                                 as ai_label,
        reason                                                as ai_reason,
        cast("at" as timestamptz)                             as ai_labelled_at
    from {{ source('predictions', 'ai_labels') }}
    where setup = 'A' and prompt_version = 1                  -- the frozen classifier only
)

select
    f.ad_id,
    f.posting_id,
    t.text_score,
    a.ai_label,
    a.ai_reason,
    a.ai_labelled_at
from {{ ref('fact_job_ad') }} f
left join text_scores t on t.ad_id = f.ad_id
left join ai_labels a   on a.ad_id = f.ad_id
where f.found_by_keyword
