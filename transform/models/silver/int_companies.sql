-- Silver, intermediate: one row per real company, with every spelling it was found under.
-- Becomes dim_company in the star schema (step 8), joined to the official register in step 6.

with

ranked as (
    select
        *,
        -- The display name is the spelling used on the most ads; ties prefer a name not in
        -- capitals, then the shorter one ("Google" over "GOOGLE ASIA PACIFIC PTE. LTD.").
        row_number() over (
            partition by company_id
            order by ads desc, (company_name = upper(company_name)), length(company_name), company_name
        )                                                     as spelling_rank
    from {{ ref('int_company_aliases') }}
)

select
    company_id,
    case when bool_or(is_anonymous) then 'Anonymous poster'     -- not a real company name
         -- some job feeds wrap names in number codes ("4195 Entegris Asia Pte. Ltd.",
         -- "8859 Evonik Methionine SEA Pte. Ltd. 8859"): matching already ignores them
         -- (step 6); the displayed name drops them too
         else trim(regexp_replace(max(case when spelling_rank = 1 then company_name end),
                                  '^\d{3,}\s+|\s+\d{3,}$', '', 'g'))
    end                                                       as company_name,
    list(company_name order by ads desc)                      as spellings,
    count(*)                                                  as spelling_count,
    sum(ads)                                                  as ads,
    bool_or(is_anonymous)                                     as is_anonymous,
    bool_or(is_job_platform)                                  as is_job_platform,
    bool_or(is_employer_hidden)                               as is_employer_hidden  -- never a buyer lead
from ranked
group by company_id
