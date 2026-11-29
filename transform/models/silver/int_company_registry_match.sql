-- Silver: each company from the ads matched to its ACRA registration (UEN), where possible.
--
-- The match ladder, most certain first. A company takes its best rung only:
--   0 manual_override    a hand-checked UEN from seed registry_overrides, for brands whose
--                        legal name shares no words with the brand (OCBC is registered as
--                        Oversea-Chinese Banking Corporation Limited)
--   1 exact_legal_name   an ad spelling equals a current registered name
--   2 standard_name      cleaned names are equal ("Google" = "GOOGLE ASIA PACIFIC PTE. LTD."),
--                        live entities only, and only for names of 4 or more characters
-- Rule 2 was tightened after reading samples (BUILD_LOG step 14): short cleaned names such as
-- "fp" (from "FP Global") hit unrelated firms, and deregistered entities cannot be posting jobs.
-- Matching on FORMER names was tested and dropped: about half the matches were wrong even
-- when the former name matched exactly, because short brand names are reused ("HP" was once
-- the legal name of EHP Pte. Ltd., an electrical firm).
-- When several entities tie on the best rung (Google has three live entities called
-- "google" once cleaned), one is chosen by a stated rule and the match is flagged ambiguous:
-- live first, companies before sole proprietors, more officers, then older. Whether the tied
-- entities share an industry is recorded too: Google's three do, Akamai's two do not.
-- Companies whose employer is hidden (anonymous posters, job platforms) are never matched.

with

spellings as (
    select company_id, company_name, replace(standard_name, ' ', '') as spelling_key
    from {{ ref('int_company_aliases') }}
    where not is_employer_hidden
),

-- every key a company can be found under: its id, and each spelling's own cleaned name
-- (an alias may point "govtech" elsewhere, but the spelling itself is still worth trying)
company_keys as (
    select distinct company_id, company_id as match_key from spellings
    union
    select distinct company_id, spelling_key from spellings where spelling_key <> ''
),

candidates as (
    select company_id, uen, 0 as rung
    from {{ ref('registry_overrides') }}

    union all

    select s.company_id, n.uen, 1 as rung
    from spellings s
    join {{ ref('int_acra_names') }} n
      on n.name_kind = 'current'
     and upper(trim(n.registered_name)) = upper(trim(s.company_name))

    union all

    select k.company_id, n.uen, 2 as rung
    from company_keys k
    join {{ ref('int_acra_names') }} n
      on n.name_kind = 'current' and n.is_live
     and n.match_key = k.match_key
     and length(k.match_key) >= 4
),

best_rung as (
    select company_id, min(rung) as rung
    from candidates
    group by company_id
),

ranked as (
    select
        c.company_id,
        c.uen,
        c.rung,
        count(distinct c.uen) over (partition by c.company_id)  as candidate_count,
        -- do the tied entities share an industry? (first two digits of the SSIC code)
        count(distinct left(e.primary_ssic_code, 2)) over (partition by c.company_id) = 1
                                                                as industry_consistent,
        row_number() over (
            partition by c.company_id
            order by e.is_live desc,
                     case e.entity_type when 'Local Company' then 1 when 'Foreign Company Branch' then 2
                                        when 'Limited Liability Partnership' then 3 else 4 end,
                     e.officers desc nulls last,
                     e.registered_on,
                     c.uen
        )                                                    as choice
    from (select distinct candidates.* from candidates
          join best_rung using (company_id, rung)) c
    join {{ ref('bronze_acra_entities') }} e on e.uen = c.uen
)

select
    co.company_id,
    co.company_name,
    r.uen,
    case r.rung when 0 then 'manual_override' when 1 then 'exact_legal_name' when 2 then 'standard_name'
                else 'unmatched' end
                                                             as match_method,
    coalesce(r.candidate_count, 0)                           as candidate_count,
    coalesce(r.candidate_count > 1, false)                   as is_ambiguous,
    r.industry_consistent,
    -- How far the match can be trusted. Low: tied entities in different industries, so the
    -- chosen entity's industry and size are not used, though the candidate UEN is kept.
    case when r.uen is null then null
         when r.candidate_count = 1 then 'high'
         when r.industry_consistent then 'medium'
         else 'low'
    end                                                      as match_confidence
from {{ ref('int_companies') }} co
left join ranked r on r.company_id = co.company_id and r.choice = 1
where not co.is_employer_hidden
