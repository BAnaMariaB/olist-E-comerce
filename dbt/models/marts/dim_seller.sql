with sales as (
    select
        items.seller_id,
        count(distinct items.order_id) as order_count,
        min(orders.purchased_at)::date as first_sale_date,
        max(orders.purchased_at)::date as last_sale_date
    from {{ ref('stg_order_items') }} as items
    inner join {{ ref('int_orders') }} as orders using (order_id)
    where orders.is_revenue_status = 1
    group by items.seller_id
)

select
    sellers.seller_id,
    sellers.zip_code_prefix,
    sellers.city,
    sellers.state,
    sales.first_sale_date,
    sales.last_sale_date,
    coalesce(sales.order_count, 0) as order_count,
    (coalesce(sales.order_count, 0) >= 30)::integer as is_rankable
from {{ ref('stg_sellers') }} as sellers
left join sales using (seller_id)
