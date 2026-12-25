select
    items.order_item_key,
    items.order_id,
    items.order_item_number,
    items.product_id,
    items.seller_id,
    orders.customer_unique_id,
    orders.purchased_at::date as purchase_date,
    orders.delivery_state,
    orders.order_status,
    orders.is_revenue_status,
    items.shipping_limit_at,
    items.price,
    items.freight_value,
    items.price + items.freight_value as item_total,
    (items.price + items.freight_value) * orders.is_revenue_status as revenue,
    (items.freight_value / nullif(items.price, 0))::numeric(18, 8) as freight_ratio,
    (items.freight_value >= 0.5 * items.price)::integer as is_high_freight
from {{ ref('stg_order_items') }} as items
inner join {{ ref('int_orders') }} as orders using (order_id)
