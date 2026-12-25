{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='order_id',
    on_schema_change='fail',
    schema=var('fact_schema', 'marts'),
    indexes=[{'columns': ['purchase_date', 'delivery_state', 'is_revenue_status', 'revenue', 'review_score', 'is_late', 'is_delivered_with_dates']}],
    grants={'+select': ['marts_regional']},
    post_hook="{{ restrict_to_region('delivery_state') }}"
) }}
-- The index lets the monthly charts and KPI tiles read their columns without the table. See docs/performance.md.

select
    orders.order_id,
    orders.customer_unique_id,
    orders.purchased_at::date as purchase_date,
    orders.delivery_zip_code_prefix,
    orders.delivery_city,
    orders.delivery_state,
    orders.order_status,

    orders.purchased_at,
    orders.approved_at,
    orders.handed_to_carrier_at,
    orders.delivered_at,
    orders.estimated_delivery_at,

    orders.is_revenue_status,
    orders.is_canceled,
    orders.is_delivered_with_dates,
    orders.is_late,
    orders.has_delivery_legs,
    (reviews.order_id is not null)::integer as has_review,

    (
        case
            when orders.is_delivered = 1
                then {{ days_between('orders.purchased_at', 'orders.delivered_at') }}
        end
    )::numeric(8, 2) as delivery_days,
    (
        case
            when orders.has_delivery_legs = 1
                then {{ days_between('orders.purchased_at', 'orders.handed_to_carrier_at') }}
        end
    )::numeric(8, 2) as seller_leg_days,
    (
        case
            when orders.has_delivery_legs = 1
                then {{ days_between('orders.handed_to_carrier_at', 'orders.delivered_at') }}
        end
    )::numeric(8, 2) as carrier_leg_days,

    reviews.review_score,

    coalesce(items.item_count, 0) as item_count,
    coalesce(items.seller_count, 0) as seller_count,
    coalesce(items.items_price + items.items_freight, 0)::numeric(12, 2) as item_total,
    (
        case
            when orders.is_revenue_status = 1
                then coalesce(items.items_price + items.items_freight, 0)
            else 0
        end
    )::numeric(12, 2) as revenue,

    case
        when orders.is_delivered_with_dates = 0 then 'not delivered'
        when orders.is_late = 1 then 'late'
        else 'on time'
    end as delivery_outcome,
    (coalesce(reviews.review_score, 5) <= 2)::integer as is_low_review,
    -- Sold, but the customer had a bad experience: a late delivery or a score of 1 or 2.
    (
        orders.is_revenue_status = 1
        and (orders.is_late = 1 or coalesce(reviews.review_score, 5) <= 2)
    )::integer as is_at_risk,

    payments.payment_total::numeric(12, 2) as payment_total,
    payments.payment_count,
    payments.main_payment_type,
    payments.max_installments
from {{ ref('int_orders') }} as orders
left join {{ ref('int_order_item_totals') }} as items using (order_id)
left join {{ ref('int_order_payment_totals') }} as payments using (order_id)
left join {{ ref('int_order_latest_review') }} as reviews using (order_id)
{{ only_changed_orders('orders.order_id') }}
