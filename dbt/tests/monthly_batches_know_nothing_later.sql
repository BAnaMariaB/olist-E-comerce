-- No order may carry a date later than the end of the month it was delivered with.
-- Applies to the monthly replay, whose batches are named after their month.
select order_id, _batch_id
from {{ source('raw', 'orders') }}
where _batch_id ~ '^\d{4}-\d{2}$'
    -- Dates are ISO text: every moment of 2017-01 starts with '2017-01'.
    and greatest(
        left(order_purchase_timestamp, 7),
        left(order_approved_at, 7),
        left(order_delivered_carrier_date, 7),
        left(order_delivered_customer_date, 7)
    ) > _batch_id
