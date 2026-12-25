-- 156 orders have several reviews created on the latest day. The later answer decides.
select distinct on (order_id)
    order_id,
    review_score,
    review_created_at
from {{ ref('stg_order_reviews') }}
order by order_id asc, review_created_at desc, review_answered_at desc, review_id asc
