select
    order_id,
    sum(payment_value) as payment_total,
    count(*) as payment_count,
    max(payment_installments) as max_installments,
    -- The type that paid the most; the first payment wins a tie.
    (array_agg(payment_type order by payment_value desc, payment_number asc))[1] as main_payment_type
from {{ ref('stg_order_payments') }}
group by order_id
