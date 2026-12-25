-- The KPI rules on order status and delivery dates are written here and nowhere else.
with flagged as (
    select
        orders.*,
        customers.customer_unique_id,
        customers.zip_code_prefix as delivery_zip_code_prefix,
        customers.city as delivery_city,
        customers.state as delivery_state,
        (orders.order_status in ('delivered', 'shipped', 'invoiced', 'processing', 'approved'))::integer
            as is_revenue_status,
        (orders.order_status in ('canceled', 'unavailable'))::integer as is_canceled,
        (orders.order_status = 'delivered')::integer as is_delivered,
        (
            orders.order_status = 'delivered'
            and orders.delivered_at is not null
            and orders.estimated_delivery_at is not null
        )::integer as is_delivered_with_dates
    from {{ ref('stg_orders') }} as orders
    inner join {{ ref('stg_customers') }} as customers using (customer_id)
)

select
    *,
    -- Compared by day: the estimate is stored as midnight, so comparing times would
    -- count a delivery during the promised day as late.
    case
        when is_delivered_with_dates = 1 and delivered_at::date > estimated_delivery_at::date then 1
        else 0
    end as is_late,
    -- Some carrier dates fall before the purchase or after the delivery.
    -- Neither leg can be measured for those orders.
    case
        when is_delivered = 1 and handed_to_carrier_at between purchased_at and delivered_at then 1
        else 0
    end as has_delivery_legs
from flagged
