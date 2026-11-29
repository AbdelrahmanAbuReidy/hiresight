-- Silver, intermediate: every company spelling found in the ads, mapped to one company_id.
-- This is entity resolution in three passes, from safest to most judgement:
--   1. standardise: lower case, punctuation, legal and place endings ("Pte. Ltd.", "Singapore")
--   2. compare without spaces, so "Rolls Royce" and "RollsRoyce" meet
--   3. a hand-made alias list (seed company_aliases) for cases no rule can catch (GovTech)
-- Fuzzy matching is NOT used to merge: similar scores mixed true and false pairs
-- ("Rolls Royce ~ RollsRoyce" 0.98, "Singapore Pools ~ Singapore Post" 0.96), and wrongly
-- merging two companies is worse than missing a merge. Fuzzy pairs feed the alias list
-- only after being checked by eye (BUILD_LOG step 13).

with

names as (
    select company_name, count(*) as ads
    from {{ ref('stg_job_ads') }}
    group by company_name
),

-- Pass 1: standardise, with the shared macro (transform/macros/standardise_company_name.sql),
-- the same code that cleans ACRA and GeBIZ names in step 6.
standardised as (
    select
        *,
        {{ standardise_company_name('company_name') }}        as standard_name
    from names
),

-- Pass 1b (CLEANING_QUESTIONS Q70): agencies posted with their Careers@Gov code in front,
-- "LTA Land Transport Authority", and names left ending in "of" once the place word is gone,
-- "Land Transport Authority of Singapore". Each joins the shorter name only when that name is
-- itself a company in the ads, so the rule can never invent a company, and only when that
-- name has two words or more: in the first run, "DXC Technology" and "FTI Consulting" joined
-- companies called "Technology" and "Consulting". A missed merge (JTC, Enterprise Singapore)
-- is the safer error.
known as (
    select distinct standard_name from standardised where standard_name like '% %'
),
without_code as (
    select
        s.*,
        case when regexp_matches(s.company_name, '^[A-Z]{2,4} [A-Z]')
              and regexp_replace(s.standard_name, '^[a-z]{2,4} ', '') in (select standard_name from known)
             then regexp_replace(s.standard_name, '^[a-z]{2,4} ', '')
             else s.standard_name
        end                                                   as name_without_code
    from standardised s
),
resolved as (
    select
        w.*,
        case when w.name_without_code like '% of'
              and regexp_replace(w.name_without_code, ' of$', '') in (select standard_name from known)
             then regexp_replace(w.name_without_code, ' of$', '')
             else w.name_without_code
        end                                                   as resolved_name
    from without_code w
),
-- Anonymous posters: never resolved to a company, never grouped with each other as a buyer.
flagged as (
    select
        *,
        standard_name = ''
            or regexp_matches(lower(company_name),
                   'confidential|private advertiser|undisclosed|anonymous|^client of ')
                                                              as is_anonymous
    from resolved
),

-- Pass 3: the hand-made alias list. Also flags job platforms: hiring software and job
-- aggregators that post other employers' ads under their own name (seed job_platforms).
-- They stay separate companies, since some hire for themselves too, but the employer behind
-- their ads is hidden, as with anonymous posters.
aliased as (
    select
        f.*,
        coalesce(a.company_key, r.company_key, f.resolved_name) as company_key,
        p.standard_name is not null                           as is_job_platform
    from flagged f
    left join {{ ref('company_aliases') }} a on a.alias_key = f.standard_name
    left join {{ ref('company_aliases') }} r on r.alias_key = f.resolved_name and a.alias_key is null
    left join {{ ref('job_platforms') }} p   on p.standard_name = f.standard_name
)

select
    company_name,
    ads,
    standard_name,
    company_key,
    is_anonymous,
    is_job_platform,
    is_anonymous or is_job_platform                           as is_employer_hidden,
    -- Pass 2: the id ignores spaces, so "rolls royce" and "rollsroyce" share one company.
    case when is_anonymous then 'anonymous'
         else replace(company_key, ' ', '')
    end                                                       as company_id
from aliased
