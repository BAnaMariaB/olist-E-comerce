-- 8. In which periods did late deliveries stay high for several weeks in a row?
-- Shows: gaps and islands, finding runs of consecutive rows.
--
-- The trick: number the bad weeks 1, 2, 3... and subtract that many weeks from each date.
-- Inside an unbroken run both grow together, so the result is the same date for the whole run.
-- A missing week shifts it. That constant is the group key.
with weekly as (
    select
        dates.week_start,
        sum(orders.is_delivered_with_dates) as delivered,
        sum(orders.is_late) as late
    from marts.fct_orders as orders
    inner join marts.dim_date as dates on dates.date_day = orders.purchase_date
    where dates.is_trend_period = 1
    group by dates.week_start
),

bad_weeks as (
    select
        *,
        week_start - 7 * row_number() over (order by week_start)::integer as run_key
    from weekly
    -- 10% is about one and a half times the 6.8% average. Weeks under 100 deliveries are noise.
    where delivered >= 100 and late > 0.10 * delivered
)

select
    min(week_start) as first_week,
    max(week_start) as last_week,
    count(*) as weeks,
    sum(delivered) as delivered,
    sum(late) as late,
    -- Total late over total delivered, not the average of the weekly rates.
    round(100.0 * sum(late) / sum(delivered), 1) as late_percent
from bad_weeks
group by run_key
having count(*) >= 2
order by first_week;
