-- Source oddity, 8 orders. They are left out of delivery time and the late rate.
{{ config(severity='warn') }}
select order_id
from {{ ref('fct_orders') }}
where order_status = 'delivered' and delivered_at is null
