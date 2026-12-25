-- No join may drop or repeat a row on the way from raw to the facts.
select *
from (
    select
        'orders' as fact,
        (select count(distinct order_id) from {{ source('raw', 'orders') }}) as raw_rows,
        (select count(*) from {{ ref('fct_orders') }}) as fact_rows
    union all
    select
        'order_items',
        (select count(distinct (order_id, order_item_id)) from {{ source('raw', 'order_items') }}),
        (select count(*) from {{ ref('fct_order_items') }})
) as counts
where raw_rows <> fact_rows
