{{ config(grants={'+select': ['marts_regional']}, post_hook="{{ restrict_to_region('delivery_state') }}") }}

-- One row per seller in each order. Delivery and review belong to the whole order, so every
-- seller in it carries them. Revenue is the seller's own items only, so it still adds up.
with seller_items as (
    select
        order_id,
        seller_id,
        sum(revenue) as revenue,
        max(shipping_limit_at) as shipping_limit_at
    from {{ ref('fct_order_items') }}
    group by order_id, seller_id
)

select
    seller_items.order_id || '-' || seller_items.seller_id as seller_order_key,
    seller_items.order_id,
    seller_items.seller_id,
    orders.purchase_date,
    orders.delivery_state,
    orders.is_revenue_status,
    seller_items.revenue,
    seller_items.revenue * orders.is_at_risk as revenue_at_risk,
    orders.is_at_risk,
    orders.is_delivered_with_dates,
    orders.is_late,
    orders.has_review,
    orders.review_score,
    orders.is_low_review,
    (orders.handed_to_carrier_at is not null and seller_items.shipping_limit_at is not null)::integer
        as has_handover_dates,
    coalesce(orders.handed_to_carrier_at > seller_items.shipping_limit_at, false)::integer
        as is_handover_late,
    case
        when orders.handed_to_carrier_at is null or seller_items.shipping_limit_at is null then 'unknown'
        when orders.handed_to_carrier_at > seller_items.shipping_limit_at then 'handed over late'
        else 'handed over in time'
    end as handover_outcome
from seller_items
inner join {{ ref('fct_orders') }} as orders using (order_id)
