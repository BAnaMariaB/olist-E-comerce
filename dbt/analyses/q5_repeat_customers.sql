-- Question 5: what distinguishes customers who buy again?
-- Looks at the first order of each customer and asks if another one follows on a later day, within
-- 180 days. Only first orders up to February 2018 count, so that everyone has 180 days to come back.
with purchases as (
    select
        *,
        row_number() over (partition by customer_unique_id order by purchased_at, order_id) as position,
        min(purchase_date) over (partition by customer_unique_id) as first_date
    from {{ ref('fct_orders') }}
    where is_revenue_status = 1
),

returns as (
    select customer_unique_id, min(purchase_date) as return_date
    from purchases
    where purchase_date > first_date
    group by customer_unique_id
),

first_orders as (
    select
        purchases.*,
        coalesce(returns.return_date - purchases.first_date <= 180, false)::integer as came_back
    from purchases
    left join returns using (customer_unique_id)
    where purchases.position = 1 and purchases.purchase_date between '2017-01-01' and '2018-02-28'
),

groups as (
    select 1 as sort, 'everyone' as trait, 'everyone' as value, came_back from first_orders
    union all
    select 2, 'delivery', delivery_outcome, came_back from first_orders
    where is_delivered_with_dates = 1
    union all
    select 3, 'items in the order', case when item_count > 1 then 'two or more' else 'one' end, came_back from first_orders
    union all
    select 4, 'review score', coalesce(review_score::text, 'none'), came_back from first_orders
    union all
    select 5, 'category', category_orders.category, first_orders.came_back
    from first_orders
    inner join {{ ref('fct_category_orders') }} as category_orders using (order_id)
)

select
    trait,
    value,
    count(*) as customers,
    sum(came_back) as came_back,
    round(100 * avg(came_back), 2) as percent_back
from groups
group by sort, trait, value
having count(*) >= 1000
order by sort asc, percent_back desc
