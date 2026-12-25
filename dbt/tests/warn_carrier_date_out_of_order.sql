-- Source oddity: the carrier date falls before the purchase or after the delivery.
-- These orders keep their delivery time but have no seller or carrier leg.
{{ config(severity='warn') }}
select order_id, purchased_at, handed_to_carrier_at, delivered_at
from {{ ref('fct_orders') }}
where order_status = 'delivered'
    and (handed_to_carrier_at < purchased_at or handed_to_carrier_at > delivered_at)
