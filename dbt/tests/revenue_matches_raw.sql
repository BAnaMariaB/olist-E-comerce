-- Revenue in both facts must equal raw order_items to the cent.
-- The raw side repeats the status list on purpose, so an error in the models cannot hide here.
with raw_items as (
    select distinct on (order_id, order_item_id) order_id, price::numeric + freight_value::numeric as amount
    from {{ source('raw', 'order_items') }}
    order by order_id asc, order_item_id asc, _batch_id desc
),

raw_orders as (
    select distinct on (order_id) order_id, order_status
    from {{ source('raw', 'orders') }}
    order by order_id asc, _batch_id desc
),

totals as (
    select
        (
            select coalesce(sum(amount), 0) from raw_items
            inner join raw_orders using (order_id)
            where order_status in ('delivered', 'shipped', 'invoiced', 'processing', 'approved')
        ) as raw_revenue,
        (select coalesce(sum(revenue), 0) from {{ ref('fct_order_items') }}) as item_fact_revenue,
        (select coalesce(sum(revenue), 0) from {{ ref('fct_orders') }}) as order_fact_revenue
)

select * from totals
where raw_revenue <> item_fact_revenue or raw_revenue <> order_fact_revenue
