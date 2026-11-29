-- Data product: one row per posting and system family it names (a bridge table).
-- A posting can name several families, for example an ERP role that also mentions
-- procurement. Dashboards filter better on a bridge than on a list column: one filter on
-- system family then works on every page, and each posting is still counted once.

select distinct
    posting_id,
    unnest(system_families)                                   as system_family
from {{ ref('product_postings') }}
