-- 6. Who are the three largest sellers in each of the five largest categories?
-- Shows: top N per group, a rank and a share of the group in one pass.
--
-- WHERE runs before window functions, so the rank has to be computed in a CTE and filtered after.
-- RANK lets ties share a place. ROW_NUMBER would drop one of two equal sellers at random.
with seller_sales as (
    select
        products.category,
        items.seller_id,
        sum(items.revenue) as revenue
    from marts.fct_order_items as items
    inner join marts.dim_product as products using (product_id)
    where items.is_revenue_status = 1
    group by products.category, items.seller_id
),

with_totals as (
    select
        *,
        rank() over (partition by category order by revenue desc) as seller_rank,
        count(*) over (partition by category) as sellers_in_category,
        sum(revenue) over (partition by category) as category_revenue
    from seller_sales
),

-- DENSE_RANK gives every row of a category the same number: 1 for the largest, then 2, 3...
ranked as (
    select *, dense_rank() over (order by category_revenue desc, category asc) as category_rank
    from with_totals
)

select
    category,
    round(category_revenue) as category_revenue,
    sellers_in_category,
    seller_rank,
    left(seller_id, 8) as seller,
    round(revenue) as seller_revenue,
    round(100 * revenue / category_revenue, 1) as percent_of_category
from ranked
where category_rank <= 5 and seller_rank <= 3
order by category_rank, seller_rank;
