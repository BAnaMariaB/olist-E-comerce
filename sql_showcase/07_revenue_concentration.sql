-- 7. How many sellers bring in 50%, 80% and 95% of the revenue?
-- Shows: a cumulative share (Pareto), an explicit ROWS frame, a non-equi join.
--
-- With ORDER BY alone the default frame is RANGE, which adds all tied rows at once.
-- ROWS adds them one by one, which is what counting sellers needs.
with seller_revenue as (
    select seller_id, sum(revenue) as revenue
    from marts.fct_order_items
    where is_revenue_status = 1
    group by seller_id
),

cumulative as (
    select
        row_number() over largest_first as position,
        count(*) over () as all_sellers,
        sum(revenue) over (largest_first rows between unbounded preceding and current row)
        / sum(revenue) over () as cumulative_share
    from seller_revenue
    window largest_first as (order by revenue desc, seller_id asc)
),

targets (target_share) as (
    values (0.50), (0.80), (0.95)
)

-- The first seller whose cumulative share reaches the target.
select
    round(100 * targets.target_share) as percent_of_revenue,
    min(cumulative.position) as sellers_needed,
    max(cumulative.all_sellers) as all_sellers,
    round(100.0 * min(cumulative.position) / max(cumulative.all_sellers), 1) as percent_of_sellers
from targets
inner join cumulative on cumulative.cumulative_share >= targets.target_share
group by targets.target_share
order by targets.target_share;
