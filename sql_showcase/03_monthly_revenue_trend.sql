-- 3. How does revenue move from month to month, and against the year before?
-- Shows: a calendar table, LAG, a running total, a moving average with a window frame.
--
-- LAG counts rows, not months. If a month had no orders its row would be missing and LAG(12)
-- would silently read the wrong month. Starting from the calendar guarantees one row per month.
with months as (
    select distinct month_start, year
    from marts.dim_date
    where is_trend_period = 1
),

monthly as (
    select
        months.month_start,
        months.year,
        coalesce(sum(orders.revenue), 0) as revenue
    from months
    left join marts.fct_orders as orders
        on orders.purchase_date >= months.month_start
            and orders.purchase_date < months.month_start + interval '1 month'
    group by months.month_start, months.year
)

select
    to_char(month_start, 'YYYY-MM') as month,
    round(revenue) as revenue,
    round(100 * (revenue / lag(revenue) over by_month - 1), 1) as percent_vs_last_month,
    round(100 * (revenue / lag(revenue, 12) over by_month - 1), 1) as percent_vs_last_year,
    round(sum(revenue) over (partition by year order by month_start)) as revenue_year_to_date,
    -- Empty until three months exist: an average of one or two would look like a full one.
    case
        when row_number() over by_month >= 3
            then round(avg(revenue) over (order by month_start rows between 2 preceding and current row))
    end as three_month_average
from monthly
window by_month as (order by month_start)
order by month_start;
