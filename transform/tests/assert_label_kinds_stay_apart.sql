-- Fails if a kind of label appears where it does not belong. In September, independent and
-- adjudicated labels exist only in the blind holdout and reviewed labels only in the review
-- set; every official October label is independent (blind) and by Abdelrahman. Treating the
-- adjudicated gold as a labeller would make agreement look perfect.
select ad_id, label_set, labeller, label_kind
from {{ ref('stg_labels') }}
where (label_round = 'draft_sept' and label_kind in ('independent', 'adjudicated') and label_set <> 'holdout')
   or (label_round = 'draft_sept' and label_kind = 'reviewed' and label_set <> 'review')
   or (labeller = 'gold' and label_kind <> 'adjudicated')
   or (label_round = 'final_oct' and (label_kind <> 'independent' or labeller <> 'abdelrahman'
                                      or label_set not in ('training', 'test')))
