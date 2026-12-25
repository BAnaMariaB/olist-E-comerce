-- 10. When an order mixes categories, which ones go together?
-- Shows: a self-join, pairs without duplicates, lift, choosing the right base.
--
-- Lift compares the real number of joint orders with the number expected if the two categories
-- were independent. Raw counts alone would mostly list the largest categories.
-- The base is orders with two categories or more. Most orders hold a single item, so against
-- all orders almost every pair would score far below 1, only because baskets are small.
with counted as (
    -- One row per category in each order, so quantity does not matter.
    select
        order_id,
        category,
        count(*) over (partition by order_id) as categories_in_order
    from marts.fct_category_orders
    where is_revenue_status = 1 and category <> 'unknown'
),

order_categories as (
    select order_id, category
    from counted
    where categories_in_order >= 2
),

category_sizes as (
    select category, count(*) as orders
    from order_categories
    group by category
),

order_count as (
    select count(distinct order_id) as orders from order_categories
),

pairs as (
    select
        first.category as category_a,
        second.category as category_b,
        count(*) as orders_together
    from order_categories as first
    -- "<" rather than "<>": each pair appears once, not as A-B and B-A, and never as A-A.
    inner join order_categories as second
        on second.order_id = first.order_id and first.category < second.category
    group by first.category, second.category
)

select
    pairs.category_a,
    pairs.category_b,
    pairs.orders_together,
    order_count.orders as mixed_orders,
    round(size_a.orders::numeric * size_b.orders / order_count.orders, 1) as expected_by_chance,
    round(pairs.orders_together * order_count.orders::numeric / (size_a.orders::numeric * size_b.orders), 2) as lift
from pairs
inner join category_sizes as size_a on size_a.category = pairs.category_a
inner join category_sizes as size_b on size_b.category = pairs.category_b
cross join order_count
-- Rare pairs give huge lifts by accident.
where pairs.orders_together >= 10
order by pairs.orders_together desc, pairs.category_a asc, pairs.category_b asc
limit 10;
