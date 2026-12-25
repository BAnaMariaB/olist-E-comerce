-- 5. When customers do come back, how long do they take?
-- Shows: LEAD to read the next row, percentiles, intervals.
--
-- The median matters here: a few customers return after more than a year and pull the average up.
with ordered as (
    select
        customer_unique_id,
        purchased_at,
        lead(purchased_at) over by_customer as next_purchased_at,
        row_number() over by_customer as position
    from marts.fct_orders
    where is_revenue_status = 1
    -- order_id breaks ties between orders placed in the same second.
    window by_customer as (partition by customer_unique_id order by purchased_at, order_id)
),

second_orders as (
    -- The filter is on position 1 only, after LEAD has run. Filtering earlier would remove
    -- the second order before LEAD could see it.
    select next_purchased_at - purchased_at as gap
    from ordered
    where position = 1 and next_purchased_at is not null
)

select
    count(*) as customers_with_a_second_order,
    round(100.0 * count(*) filter (where gap <= interval '24 hours') / count(*), 1) as percent_within_a_day,
    round(100.0 * count(*) filter (where gap <= interval '30 days') / count(*), 1) as percent_within_30_days,
    round(100.0 * count(*) filter (where gap <= interval '90 days') / count(*), 1) as percent_within_90_days,
    round((extract(epoch from percentile_cont(0.5) within group (order by gap)) / 86400)::numeric, 1) as median_days,
    round((extract(epoch from avg(gap)) / 86400)::numeric, 1) as average_days
from second_orders;
