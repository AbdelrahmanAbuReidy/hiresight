-- Modelling, rungs 0 and 1: buyer predictions from rules, for every keyword-matched ad.
-- Designs frozen in docs/MODELLING_PLAN.md before they were scored. Nothing here is learned
-- from labels.
--
--   rung 0  keyword baseline: every keyword-matched ad is a lead
--   rung 1  the same, unless the ad shows it comes from a seller or a hidden employer:
--             registers mark the company as a seller (ACRA role hint, government IT supplier)
--             the employer is hidden (anonymous poster or job platform)
--             the company name says staffing (labelling guide, Rule A)
--             the text says the job is for a client (Rule A)
-- rung1_reason records the first rule that removed the ad, for error analysis.

with

ads as (
    select
        f.ad_id,
        f.posting_id,
        f.company_key,
        lower(f.title || ' ' || f.description)                as text_lower,
        lower(c.company_name)                                 as company_lower,
        c.role_hint,
        coalesce(c.sells_it_to_government, false)             as sells_it_to_government,
        coalesce(c.is_employer_hidden, false)                 as is_employer_hidden
    from {{ ref('fact_job_ad') }} f
    join {{ ref('dim_company') }} c on c.company_key = f.company_key
    where f.found_by_keyword
),

reasons as (
    select
        *,
        case
            when role_hint is not null                        then 'registry: ' || lower(role_hint)
            when sells_it_to_government                       then 'registry: government IT supplier'
            when is_employer_hidden                           then 'hidden employer'
            when regexp_matches(company_lower,
                 'recruit|staffing|manpower|talent|headhunt|personnel|executive search|employment agency')
                                                              then 'staffing name'
            when regexp_matches(text_lower, 'our client|my client|on behalf of|partnering with')
                                                              then 'for a client'
        end                                                   as rung1_reason
    from ads
)

select
    ad_id,
    posting_id,
    company_key,
    true                                                      as rung0_buyer,
    rung1_reason is null                                      as rung1_buyer,
    rung1_reason
from reasons
