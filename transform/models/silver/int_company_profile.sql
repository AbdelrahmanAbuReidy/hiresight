-- Silver: one row per company, combining everything known about it from three sources:
--   the ads (how much it hires), ACRA (what it is) and GeBIZ (what it buys or sells).
-- Becomes dim_company in the star schema (step 8).
--
-- ACRA details are used only when the registry match is high or medium confidence; a low
-- confidence match (tied entities in different industries) keeps its candidate UEN but
-- contributes no industry or size, so a wrong entity cannot mislabel the company.

with

reg as (
    select
        m.company_id,
        m.uen,
        m.match_method,
        m.match_confidence,
        e.entity_name                                         as registered_name,
        e.entity_type,
        e.company_type,
        e.registered_on,
        e.officers,
        e.primary_ssic_code,
        s.industry,
        s.role_hint
    from {{ ref('int_company_registry_match') }} m
    left join {{ ref('bronze_acra_entities') }} e
           on e.uen = m.uen and m.match_confidence in ('high', 'medium')
    left join {{ ref('ssic_sections') }} s
           on try_cast(left(e.primary_ssic_code, 2) as integer) between s.division_from and s.division_to
),

bought as (
    select
        buyer_company_id                                      as company_id,
        count(*)                                              as gov_awards_bought,
        count(*) filter (where is_it_purchase)                as gov_it_awards_bought,
        sum(awarded_amount_sgd) filter (where is_it_purchase) as gov_it_amount_bought_sgd,
        max(award_date) filter (where is_it_purchase)         as last_gov_it_award_bought
    from {{ ref('int_tender_awards') }}
    where buyer_company_id is not null
    group by 1
),

won as (
    select
        supplier_company_id                                   as company_id,
        count(*)                                              as gov_awards_won,
        count(*) filter (where is_it_purchase)                as gov_it_awards_won,
        sum(awarded_amount_sgd) filter (where is_it_purchase) as gov_it_amount_won_sgd
    from {{ ref('int_tender_awards') }}
    where supplier_company_id is not null
    group by 1
),

hiring as (
    select company_id, count(*) as ads, count(distinct posting_id) as postings
    from {{ ref('int_job_ads_enriched') }}
    group by 1
)

select
    c.company_id,
    c.company_name,
    c.is_anonymous,
    c.is_job_platform,
    c.is_employer_hidden,
    h.ads,
    h.postings,

    -- what it is (ACRA)
    r.uen,
    coalesce(r.match_method, 'not matched')                   as registry_match_method,
    r.match_confidence                                        as registry_match_confidence,
    r.registered_name,
    r.entity_type,
    r.company_type,
    r.registered_on,
    date_diff('year', r.registered_on, current_date)          as years_registered,
    r.officers,
    r.primary_ssic_code,
    r.industry,
    r.role_hint,                                              -- IT vendor, Consultancy, Recruitment agency
    -- What users are warned about (CLEANING_QUESTIONS Q66): the role hint without regional head
    -- offices. ACRA class 7010, activities of head offices, shares division 70 with management
    -- consultancy, but a head office can be a buyer. role_hint stays as it was frozen for the
    -- model comparison (rule_predictions); the product and the market mart use this one.
    -- Hand corrections where the registered class misdescribes the company (seed
    -- seller_hint_corrections, Q72: a recruiter registered as a consultancy, an investor's
    -- employing entity registered as one); an empty hint there means no warning.
    case
        when hc.company_id is not null then nullif(hc.seller_hint, '')
        when r.role_hint = 'Consultancy' and r.primary_ssic_code like '7010%' then null
        else r.role_hint
    end                                                       as seller_hint,

    -- government (GeBIZ)
    b.company_id is not null                                  as is_government_buyer,
    coalesce(b.gov_awards_bought, 0)                          as gov_awards_bought,
    coalesce(b.gov_it_awards_bought, 0)                       as gov_it_awards_bought,
    b.gov_it_amount_bought_sgd,
    b.last_gov_it_award_bought,
    coalesce(w.gov_awards_won, 0)                             as gov_awards_won,
    coalesce(w.gov_it_awards_won, 0)                          as gov_it_awards_won,
    w.gov_it_amount_won_sgd,
    coalesce(w.gov_it_awards_won, 0) > 0                      as sells_it_to_government

from {{ ref('int_companies') }} c
left join reg r     on r.company_id = c.company_id
left join bought b  on b.company_id = c.company_id
left join won w     on w.company_id = c.company_id
left join {{ ref('seller_hint_corrections') }} hc on hc.company_id = c.company_id
left join hiring h  on h.company_id = c.company_id
