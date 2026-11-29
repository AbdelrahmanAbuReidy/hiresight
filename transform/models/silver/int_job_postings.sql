-- Silver, intermediate: groups reposts into postings.
-- Deduplicating by ad id is not enough: a company can post the same job again under a new
-- id (Standard Chartered posted one "Senior Engineer" ad, word for word, 10 times in 17
-- days). Counting every ad would overstate demand.
--
-- An ad is a repost of the previous ad in its group when ALL of these hold:
--   same company (after entity resolution, step 5) and same title (lower case, no punctuation)
--   posted within 30 days of the previous ad
--   the descriptions share at least 70% of their words (word overlap, see below)
-- Each run of reposts is one posting, identified by the id of its first ad.
-- Nothing is removed: every ad keeps its row and gains a posting_id.

with

normalised as (
    select
        a.ad_id,
        a.posted_date,
        a.description,
        -- the resolved company, so "OCBC" and "OCBC Bank" reposts are caught. Anonymous
        -- posters keep their own spelling: two "Confidential" ads are not one company.
        case when c.is_anonymous then 'anonymous:' || lower(trim(a.company_name))
             else c.company_id
        end                                                         as company_key,
        -- the set of distinct words in the description, for comparing texts
        list_distinct(string_split_regex(
            trim(lower(regexp_replace(a.description, '[^A-Za-z0-9 ]', ' ', 'g'))), '\s+'))
                                                                    as description_words,
        trim(regexp_replace(regexp_replace(lower(a.title), '[^a-z0-9 ]', ' ', 'g'), '\s+', ' ', 'g'))
                                                                    as title_key
    from {{ ref('stg_job_ads') }} a
    join {{ ref('int_company_aliases') }} c on c.company_name = a.company_name
),

-- lag() reads a value from the previous row in the same group: here, the previous ad with
-- the same company and title, in date order.
compared as (
    select
        *,
        lag(posted_date) over same_job                              as previous_posted_date,
        lag(description_words) over same_job                        as previous_words
    from normalised
    window same_job as (partition by company_key, title_key order by posted_date, ad_id)
),

-- Word overlap (Jaccard similarity): words the two descriptions share, divided by all
-- distinct words in either. 1 means the same words, 0 means none in common.
-- Words are compared rather than characters because Adzuna cuts every description at 500
-- characters: when a company adds a header line to a reposted ad, the same amount of text
-- falls off the end, so a character comparison calls an unchanged ad 23% different.
-- The 0.7 cut-off was chosen by judging pairs by eye: every repost scored 0.75 or more,
-- every different job 0.66 or less (BUILD_LOG step 12).
scored as (
    select
        *,
        case when previous_words is not null then                   -- first ad: nothing to compare
            len(list_intersect(description_words, previous_words))
                / len(list_distinct(list_concat(description_words, previous_words)))::double
        end                                                         as description_similarity
    from compared
),

flagged as (
    select
        *,
        previous_posted_date is not null
            and posted_date - previous_posted_date <= 30
            and description_similarity >= 0.7                       as is_repost
    from scored
),

-- "Gaps and islands": a running count of the ads that START a new posting gives every
-- ad in the same run of reposts the same number.
numbered as (
    select
        *,
        sum(case when is_repost then 0 else 1 end) over (
            partition by company_key, title_key
            order by posted_date, ad_id
            rows between unbounded preceding and current row
        )                                                           as posting_number
    from flagged
)

select
    ad_id,
    first_value(ad_id) over (
        partition by company_key, title_key, posting_number
        order by posted_date, ad_id
    )                                                               as posting_id,
    is_repost,
    round(description_similarity, 3)                                as description_similarity,
    company_key,
    title_key
from numbered
