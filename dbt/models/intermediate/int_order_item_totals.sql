select
    order_id,
    count(*) as item_count,
    count(distinct seller_id) as seller_count,
    sum(price) as items_price,
    sum(freight_value) as items_freight
from {{ ref('stg_order_items') }}
group by order_id
