-- Question 4: which categories combine high revenue with poor reviews?
-- top_seller_*: how much of the category rests on its largest seller.
with categories as (
    select
        category,
        sum(revenue) as revenue,
        sum(is_revenue_status) as orders,
        sum(revenue_at_risk) as revenue_at_risk,
        avg(review_score) as score,
        sum(has_review) as reviews,
        avg(review_score) filter (where delivery_outcome = 'on time') as score_on_time
    from (
        select category_orders.*, orders.delivery_outcome
        from {{ ref('fct_category_orders') }} as category_orders
        inner join {{ ref('fct_orders') }} as orders using (order_id)
    ) as with_outcome
    group by category
),

category_sellers as (
    select
        products.category,
        items.seller_id,
        sum(items.revenue) as revenue,
        row_number() over (partition by products.category order by sum(items.revenue) desc) as position
    from {{ ref('fct_order_items') }} as items
    inner join {{ ref('dim_product') }} as products using (product_id)
    group by products.category, items.seller_id
)

select
    categories.category,
    round(categories.revenue) as revenue,
    categories.orders,
    round(categories.score, 2) as score,
    categories.reviews,
    round(categories.score_on_time, 2) as score_on_time,
    round(categories.revenue_at_risk) as revenue_at_risk,
    round(100 * categories.revenue_at_risk / categories.revenue, 1) as at_risk_percent,
    left(category_sellers.seller_id, 8) as top_seller,
    round(100 * category_sellers.revenue / categories.revenue, 1) as top_seller_percent
from categories
inner join category_sellers on category_sellers.category = categories.category and category_sellers.position = 1
where categories.orders >= 1000
order by categories.score
