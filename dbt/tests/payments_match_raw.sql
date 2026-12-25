-- Adding payments to the order fact must neither lose nor repeat any.
with raw_payments as (
    select distinct on (order_id, payment_sequential) payment_value::numeric as amount
    from {{ source('raw', 'order_payments') }}
    order by order_id asc, payment_sequential asc, _batch_id desc
)

select raw_total, fact_total
from (
    select
        (select coalesce(sum(amount), 0) from raw_payments) as raw_total,
        (select coalesce(sum(payment_total), 0) from {{ ref('fct_orders') }}) as fact_total
) as totals
where raw_total <> fact_total
