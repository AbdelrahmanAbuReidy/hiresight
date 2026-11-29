-- Silver: one clean row per job ad.
-- Each CTE below does one cleaning job, in order. Raw values are never edited in place;
-- every cleaned column is new, and audit flags record which ads each rule changed, so the
-- cleaning log (silver_cleaning_log) can count them.

with

-- 1. Deduplicate. bronze_ads holds one copy per day and per search term that returned the
--    ad. Number the copies of each ad from the earliest collected, and keep copy 1.
--    search_term breaks ties between copies collected in the same run, so the same copy is
--    always chosen (a deterministic result).
first_copy as (
    select *
    from {{ ref('bronze_ads') }}
    qualify row_number() over (
        partition by ad_id
        order by fetched_at, search_term
    ) = 1
),

-- 2. Times. Adzuna sends UTC text such as 2026-10-12T23:00:00Z. Singapore is 8 hours ahead,
--    so that ad was posted at 07:00 on 13 October locally. Both are stored, without relying
--    on the time zone of whichever computer runs the build.
timed as (
    select
        *,
        created_raw::timestamptz at time zone 'UTC'              as created_utc,
        created_raw::timestamptz at time zone 'Asia/Singapore'   as created_sgt
    from first_copy
),

-- 3. Text. Steps applied in order, innermost first:
--    a. &xa; is a broken "non-breaking space" code; &amp; and similar are HTML codes
--    b. J-18808-Ljbffr is a tracking tag a job feed appends; it is not part of the ad
--    c. emails and Singapore phone numbers are replaced, because the tool will be public
--    d. runs of spaces collapse to one, and the ends are trimmed
--    Adzuna cuts descriptions at 500 characters and ends them with "…". The cut text cannot
--    be recovered, so the marker is removed and is_truncated records it.
cleaned as (
    select
        *,
        trim(regexp_replace(
            replace(replace(replace(replace(title, '&xa;', ' '), '&amp;', '&'), '&lt;', '<'), '&gt;', '>'),
            '\s+', ' ', 'g'))                                     as title_clean,
        trim(regexp_replace(
            regexp_replace(
                regexp_replace(
                    regexp_replace(
                        replace(replace(replace(replace(description, '&xa;', ' '), '&amp;', '&'), '&lt;', '<'), '&gt;', '>'),
                        '\s*J-\d+-Ljbffr\s*$', ''),                           -- b. tracking tag
                    '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', '[email removed]', 'g'),
                '(\+65[ -]?)?\b[689]\d{3}[ -]?\d{4}\b', '[phone removed]', 'g'),
            '\s+', ' ', 'g'))                                     as description_step,
        description like '%…'                                     as is_truncated,
        description like '%&xa;%' or description like '%&amp;%'
            or title like '%&xa;%' or title like '%&amp;%'        as had_html_code,
        regexp_matches(description, '\s*J-\d+-Ljbffr\s*$')       as had_tracking_tag,
        regexp_matches(description, '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
            or regexp_matches(description, '(\+65[ -]?)?\b[689]\d{3}[ -]?\d{4}\b')
                                                                  as had_contact_details
    from timed
),

-- 4. Job country. Adzuna's location field says Singapore for every ad on this board, so it
--    cannot show roles based abroad. An ad is tagged with another country only when it
--    clearly says it is based there: "Bangkok based" or "based in Dubai" in the title, a
--    "based in" phrase about the role, or "Location: Hong Kong" without "or Singapore".
--    A country merely mentioned ("covering Vietnam") does not count. Nothing is excluded.
based_abroad as (
    select
        c.ad_id,
        p.country
    from cleaned c
    join {{ ref('foreign_places') }} p
      on regexp_matches(lower(c.title_clean),
             '\b' || p.place || '[ -]based\b|based in (the )?' || p.place || '\b')
      or regexp_matches(lower(c.description_step),
             '\b' || p.place || '[ -]based (role|position)|(role|position|job) is based in (the )?'
             || p.place || '\b|work location: ?' || p.place || '\b')
      or (regexp_matches(lower(c.description_step), '\blocation: ?' || p.place || '\b')
          and not regexp_matches(lower(c.description_step), '\blocation: ?' || p.place || '[^.]{0,20}singapore'))
    qualify row_number() over (partition by c.ad_id order by length(p.place) desc) = 1   -- most specific place wins
),

terms as (
    select ad_id, count(*) as terms_matched
    from {{ ref('bridge_ad_term') }}
    group by ad_id
)

select
    c.ad_id,
    c.title_clean                                       as title,
    -- Careers@Gov titles name the hiring agency, "[Lta-Dpo] ...", and Adzuna sometimes lists
    -- the ad under another agency; the code in the title decides (CLEANING_QUESTIONS Q71)
    coalesce(g.company_name, trim(c.company_name))      as company_name,   -- normalised in step 5
    trim(c.company_name)                                as listed_company_name,  -- as Adzuna gave it
    regexp_replace(c.description_step, '\s*…$', '')     as description,
    c.created_utc,
    c.created_sgt,
    cast(c.created_sgt as date)                         as posted_date,    -- the day used in every chart
    c.collection_date                                   as first_collected_on,
    c.search_term                                       as first_found_by,
    coalesce(t.terms_matched, 0)                        as terms_matched,
    coalesce(t.terms_matched, 0) > 0                    as found_by_keyword,  -- false: only the control query found it
    coalesce(b.country, 'Singapore')                    as job_country,
    coalesce(b.country, 'Singapore') = 'Singapore'      as is_singapore,
    c.location_name,
    c.location_area,
    c.category,
    c.contract_type,
    c.contract_time,
    c.salary_min,
    c.salary_max,
    c.salary_is_predicted = '1'                         as salary_is_predicted,
    c.latitude,
    c.longitude,
    c.redirect_url,
    c.is_truncated,
    c.had_html_code,
    c.had_tracking_tag,
    c.had_contact_details,
    cast(c.created_utc as date) <> cast(c.created_sgt as date)
                                                        as date_moved_by_timezone,
    c.source_file
from cleaned c
left join based_abroad b on b.ad_id = c.ad_id
left join terms t        on t.ad_id = c.ad_id
left join {{ ref('agency_title_codes') }} g
       on g.code = upper(regexp_extract(c.title_clean, '^\[([A-Za-z]+)-', 1))
