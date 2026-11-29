-- F5 (Evaluation E3, frozen 22 Oct 2026): which consultancies and vendors are hiring most for
-- system work?
--
-- Companies the registers mark as sellers, by keyword postings in the last 30 days (Singapore
-- time). They are not buyers, but a firm hiring hard for SAP or Salesforce work may need a
-- subcontractor or partner: a different kind of lead for a small studio. Recruitment agencies
-- are left out: they place staff, they do not deliver projects.

select
    c.company_name,
    c.seller_evidence,
    c.signal_postings_last_30_days                            as postings_last_30_days,
    c.signal_postings                                         as postings_all_time,
    array_to_string(c.system_families, ', ')                  as systems
from {{ ref('product_companies') }} c
where c.seller_evidence in ('IT vendor', 'Consultancy', 'Government IT supplier')
  and c.signal_postings_last_30_days > 0
order by c.signal_postings_last_30_days desc, c.company_name
limit 15
