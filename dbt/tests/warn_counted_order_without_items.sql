-- Source oddity, 3 orders. They count as orders and bring no revenue.
{{ config(severity='warn') }}
select order_id, order_status
from {{ ref('fct_orders') }}
where is_revenue_status = 1 and item_count = 0
