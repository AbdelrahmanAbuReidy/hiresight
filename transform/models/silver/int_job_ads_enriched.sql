-- Silver, intermediate: each clean ad plus the fields a salesperson needs:
-- which posting it belongs to, which system families it is about, how senior the hire is,
-- which markets it covers, and how recent it is.

with

-- System families: an ad found by "sap" and "crm" is about ERP and CRM.
families as (
    select
        b.ad_id,
        list(distinct t.system_family order by t.system_family)    as system_families,
        bool_or(t.is_named_product)                                 as names_a_product
    from {{ ref('bridge_ad_term') }} b
    join {{ ref('search_terms') }} t on t.search_term = b.search_term
    group by b.ad_id
),

-- Markets covered: countries named in the title, such as "Account Executive - Vietnam".
-- Kept apart from job_country: covering a market is not the same as being based there.
-- "us" is skipped (it also matches "join us"), and "Bahasa Indonesia" is a language.
markets as (
    select
        a.ad_id,
        list(distinct p.country order by p.country)                 as markets_in_title
    from {{ ref('stg_job_ads') }} a
    join {{ ref('foreign_places') }} p
      on p.place <> 'us'
     and regexp_matches(lower(a.title), '\b' || p.place || '\b')
     and not regexp_matches(lower(a.title), 'bahasa ' || p.place)
    group by a.ad_id
),

latest as (
    select max(posted_date) as as_of_date from {{ ref('stg_job_ads') }}
)

select
    a.*,
    c.company_id,
    c.is_anonymous                                                  as is_anonymous_company,
    p.posting_id,
    p.is_repost,
    p.description_similarity,

    coalesce(f.system_families, [])                                 as system_families,
    coalesce(f.names_a_product, false)                              as names_a_product,

    -- Seniority from title words. The first matching rule wins, so the order matters:
    -- "Senior Manager" is a Manager, "Associate Director" is Leadership, and "Management
    -- Trainee" is Entry because "management" is not the word "manager".
    case
        when regexp_matches(lower(a.title), '\b(intern|internship|trainee|apprentice|graduate)\b')
            then 'Entry'
        when regexp_matches(lower(a.title), '\bassistant director\b')
            then 'Manager'
        when regexp_matches(lower(a.title), '\b(head|director|vp|svp|evp|vice president|chief|cto|cio|cfo|ceo|coo|cdo|general manager)\b')
            then 'Leadership'
        when regexp_matches(lower(a.title), '\b(manager|mgr)\b')
            then 'Manager'
        when regexp_matches(lower(a.title), '\b(senior|sr|lead|leader|principal|staff)\b')
            then 'Senior'
        when regexp_matches(lower(a.title), '\b(junior|jr|assistant|associate|executive|officer|coordinator|analyst|specialist|administrator|engineer|consultant|developer|architect)\b')
            then 'Professional'
        else 'Not stated'
    end                                                             as seniority_band,

    coalesce(m.markets_in_title, [])                                as markets_in_title,

    -- Recency replaces the planned "still live" flag: the collector only fetches ads from
    -- their first two days, so it never sees whether an ad is still open later.
    -- Measured against the newest ad in the data, so the same data gives the same answer.
    l.as_of_date - a.posted_date                                    as days_since_posted,
    l.as_of_date - a.posted_date <= 30                              as is_recent_30d

from {{ ref('stg_job_ads') }} a
join {{ ref('int_job_postings') }} p on p.ad_id = a.ad_id
join {{ ref('int_company_aliases') }} c on c.company_name = a.company_name
left join families f                 on f.ad_id = a.ad_id
left join markets m                  on m.ad_id = a.ad_id
cross join latest l
