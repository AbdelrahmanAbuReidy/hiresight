-- Fails if Cohen's kappa no longer matches the recorded agreement: September, Abdelrahman and
-- Claude independently, 0.53 on five labels and 0.71 on buyer or not (docs/LABEL_AGREEMENT.md);
-- and Abdelrahman's September-to-October retest on the same 50 ads, 1.00 (MODELLING_QUESTIONS Q74).
select comparison, cohens_kappa
from {{ ref('label_agreement') }}
where (comparison = 'five labels'  and cohens_kappa <> 0.53)
   or (comparison = 'buyer or not' and cohens_kappa <> 0.71)
   or (comparison = 'retest, buyer or not' and cohens_kappa <> 1.00)
