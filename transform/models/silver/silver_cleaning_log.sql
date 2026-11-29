-- The cleaning log: every cleaning step, and how many rows it affected, recomputed on
-- every build so the numbers in the write-up can never drift from the data.

with
bronze as (select count(*) as copies, count(distinct ad_id) as unique_ads from {{ ref('bronze_ads') }}),
ads    as (select * from {{ ref('stg_job_ads') }}),
post   as (select * from {{ ref('int_job_postings') }}),
co     as (select * from {{ ref('int_company_aliases') }}),
prof   as (select * from {{ ref('int_company_profile') }})

select 1 as step, 'Ad copies in bronze (one per day and search term)' as cleaning_step,
       (select copies from bronze) as rows_affected
union all
select 2, 'Duplicate copies removed',
       (select copies - unique_ads from bronze)
union all
select 3, 'Unique ads kept in silver',
       (select count(*) from ads)
union all
select 4, 'Ads found by at least one system keyword',
       (select count(*) from ads where found_by_keyword)
union all
select 5, 'Ads found only by the control query',
       (select count(*) from ads where not found_by_keyword)
union all
select 6, 'Ads matched by more than one keyword',
       (select count(*) from ads where terms_matched > 1)
union all
select 7, 'Posting date moved to the next day by converting UTC to Singapore time',
       (select count(*) from ads where date_moved_by_timezone)
union all
select 8, 'HTML codes decoded (&xa; and similar)',
       (select count(*) from ads where had_html_code)
union all
select 9, 'Job feed tracking tag removed',
       (select count(*) from ads where had_tracking_tag)
union all
select 10, 'Contact details removed (emails, Singapore phone numbers)',
       (select count(*) from ads where had_contact_details)
union all
select 11, 'Descriptions cut at 500 characters by Adzuna (flagged, cannot be recovered)',
       (select count(*) from ads where is_truncated)
union all
select 12, 'Ads tagged as based outside Singapore (kept, not excluded)',
       (select count(*) from ads where not is_singapore)
union all
select 13, 'Ads that repost an earlier ad (same company and title, within 30 days, 70% of words shared)',
       (select count(*) from post where is_repost)
union all
select 14, 'Distinct job postings after grouping reposts',
       (select count(distinct posting_id) from post)
union all
select 15, 'Company spellings as written',
       (select count(*) from co)
union all
select 16, 'Companies after entity resolution (anonymous posters counted once)',
       (select count(distinct company_id) from co)
union all
select 17, 'Ads whose real employer is hidden (anonymous posters and job platforms)',
       (select sum(ads) from co where is_employer_hidden)
union all
select 18, 'Companies matched to the ACRA register with high or medium confidence',
       (select count(*) from prof where registry_match_confidence in ('high', 'medium'))
union all
select 19, 'Ads from those reliably matched companies',
       (select sum(ads) from prof where registry_match_confidence in ('high', 'medium'))
union all
select 20, 'Companies identified as government buyers through GeBIZ',
       (select count(*) from prof where is_government_buyer)
union all
select 21, 'Companies that have won government IT contracts',
       (select count(*) from prof where sells_it_to_government)
