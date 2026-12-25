{{ config(grants={'+select': ['marts_regional']}, post_hook="{{ restrict_to_region('delivery_state') }}") }}

-- One row per product category in each order, so that a review counts once per category
-- however many items were bought. Revenue is the category's own items only.
with category_items as (
    select
        items.order_id,
        products.category,
        sum(items.revenue) as revenue,
        count(*) as item_count,
        count(items.freight_ratio) as priced_item_count,
        sum(items.freight_ratio) as freight_ratio_total,
        sum(items.is_high_freight) as high_freight_items
    from {{ ref('fct_order_items') }} as items
    inner join {{ ref('dim_product') }} as products using (product_id)
    group by items.order_id, products.category
)

select
    category_items.order_id || '-' || category_items.category as category_order_key,
    category_items.order_id,
    category_items.category,
    orders.purchase_date,
    orders.delivery_state,
    orders.is_revenue_status,
    category_items.revenue,
    category_items.revenue * orders.is_at_risk as revenue_at_risk,
    orders.is_at_risk,
    orders.is_delivered_with_dates,
    orders.is_late,
    orders.has_review,
    orders.review_score,
    orders.is_low_review,
    category_items.item_count,
    category_items.priced_item_count,
    category_items.freight_ratio_total,
    category_items.high_freight_items
from category_items
inner join {{ ref('fct_orders') }} as orders using (order_id)
