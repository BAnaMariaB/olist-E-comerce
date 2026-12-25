-- Question 3: how much of the revenue growth comes from more orders, and how much from bigger ones?
-- Same months in both years. Logarithms make the two parts add up to the whole growth.
with years as (
    select
        dates.year,
        sum(orders.revenue) as revenue,
        sum(orders.is_revenue_status) as orders,
        sum(orders.revenue) / sum(orders.is_revenue_status) as average_order_value
    from {{ ref('fct_orders') }} as orders
    inner join {{ ref('dim_date') }} as dates on dates.date_day = orders.purchase_date
    where dates.year in (2017, 2018) and dates.month <= 8
    group by dates.year
),

quarters as (
    select
        sum(is_revenue_status) filter (where purchase_date between '2018-01-01' and '2018-03-31') / 3.0 as orders_jan_mar_2018,
        sum(is_revenue_status) filter (where purchase_date between '2018-06-01' and '2018-08-31') / 3.0 as orders_jun_aug_2018
    from {{ ref('fct_orders') }}
)

select
    round(before.revenue) as revenue_2017,
    round(after.revenue) as revenue_2018,
    round(100 * (after.revenue / before.revenue - 1), 1) as revenue_growth_percent,
    round(100 * (after.orders::numeric / before.orders - 1), 1) as order_growth_percent,
    round(100 * (after.average_order_value / before.average_order_value - 1), 1) as order_value_growth_percent,
    round(100 * ln(after.orders::numeric / before.orders) / ln(after.revenue / before.revenue), 1)
        as percent_of_growth_from_orders,
    round(quarters.orders_jan_mar_2018) as orders_per_month_jan_mar_2018,
    round(quarters.orders_jun_aug_2018) as orders_per_month_jun_aug_2018
from years as before
inner join years as after on before.year = 2017 and after.year = 2018
cross join quarters
