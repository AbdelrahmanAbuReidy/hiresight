-- Fails if the data product could break Adzuna's terms or expose personal data.
-- Each check returns a row describing the problem it found.
--   1. no product table has a description or salary column (Adzuna's raw text stays private)
--   2. every posting has a link to the original Adzuna ad and the "Powered by Adzuna" credit (Adzuna's condition, 1 Nov 2026)
--   3. no email address or Singapore phone number appears in any title or AI reason
--   4. no anonymous poster or job platform appears as a company

select 'forbidden column ' || table_name || '.' || column_name as problem
from information_schema.columns
where table_name like 'product_%'
  and column_name in ('description', 'salary_min', 'salary_max', 'created_raw')

union all

select 'missing link or credit on posting ' || posting_id
from {{ ref('product_postings') }}
where ad_url is null
   or not starts_with(ad_url, 'https://www.adzuna.sg/')
   or source_credit <> 'Powered by Adzuna'

union all

select 'contact detail in title or AI reason of posting ' || posting_id
from {{ ref('product_postings') }}
where regexp_matches(title || ' ' || coalesce(ai_reason, ''), '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
   or regexp_matches(title || ' ' || coalesce(ai_reason, ''), '(\+65[ -]?)?\b[689]\d{3}[ -]?\d{4}\b')

union all

select 'hidden employer in product: ' || p.company_name
from {{ ref('product_companies') }} p
join {{ ref('dim_company') }} c using (company_key)
where c.is_employer_hidden
