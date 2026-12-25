{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='order_id',
    on_schema_change='fail',
    schema=var('fact_schema', 'marts'),
    grants={'+select': ['marts_regional']},
    post_hook="{{ restrict_to_region('delivery_state') }}"
) }}

-- unique_key is the order, not the item: all rows of a changed order are replaced together.
select
    items.order_item_key,
    items.order_id,
    items.order_item_number,
    items.product_id,
    items.seller_id,
    accounts.account_version_key,
    orders.customer_unique_id,
    orders.purchased_at::date as purchase_date,
    orders.delivery_state,
    orders.order_status,
    orders.is_revenue_status,
    items.shipping_limit_at,
    items.price,
    items.freight_value,
    (items.price + items.freight_value)::numeric(12, 2) as item_total,
    ((items.price + items.freight_value) * orders.is_revenue_status)::numeric(12, 2) as revenue,
    (items.freight_value / nullif(items.price, 0))::numeric(18, 8) as freight_ratio,
    (items.freight_value >= 0.5 * items.price)::integer as is_high_freight
from {{ ref('stg_order_items') }} as items
inner join {{ ref('int_orders') }} as orders using (order_id)
-- The version of the seller's account that was valid at the moment of the purchase.
left join {{ ref('dim_account') }} as accounts
    on items.seller_id = accounts.seller_id
        and orders.purchased_at >= accounts.valid_from
        and orders.purchased_at < coalesce(accounts.valid_to, 'infinity')
{{ only_changed_orders('items.order_id') }}
