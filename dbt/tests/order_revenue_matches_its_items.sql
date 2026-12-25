select orders.order_id, orders.revenue, coalesce(items.revenue, 0) as items_revenue
from {{ ref('fct_orders') }} as orders
left join (
    select order_id, sum(revenue) as revenue from {{ ref('fct_order_items') }}
    group by order_id
) as items using (order_id)
where orders.revenue <> coalesce(items.revenue, 0)
