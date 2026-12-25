select
    order_id || '-' || payment_sequential as order_payment_key,
    order_id,
    payment_sequential::integer as payment_number,
    payment_type,
    payment_installments::integer as payment_installments,
    payment_value::numeric(12, 2) as payment_value
from ({{ latest_version('order_payments', ['order_id', 'payment_sequential']) }}) as latest
