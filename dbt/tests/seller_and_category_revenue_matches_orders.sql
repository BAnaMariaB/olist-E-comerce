-- Splitting orders by seller or by category must not lose or repeat any revenue.
with totals as (
    select
        (select sum(revenue) from {{ ref('fct_orders') }}) as orders_revenue,
        (select sum(revenue) from {{ ref('fct_seller_orders') }}) as seller_revenue,
        (select sum(revenue) from {{ ref('fct_category_orders') }}) as category_revenue,
        (select sum(revenue) from {{ ref('seller_scorecard') }}) as scorecard_revenue,
        (select sum(revenue * is_at_risk) from {{ ref('fct_orders') }}) as orders_at_risk,
        (select sum(revenue_at_risk) from {{ ref('fct_seller_orders') }}) as seller_at_risk,
        (select sum(revenue_at_risk) from {{ ref('fct_category_orders') }}) as category_at_risk
)

select * from totals
where orders_revenue <> seller_revenue
    or orders_revenue <> category_revenue
    or orders_revenue <> scorecard_revenue
    or orders_at_risk <> seller_at_risk
    or orders_at_risk <> category_at_risk
